"""Plain PDF source (LaTeX) for the stills of render_unseen.py: per class what was caught and missed, then the
normal videos that were flagged.

  python scripts/unseen_report.py --dir results/2026-11-26_look/unseen_ucf/examples_private   # writes unseen_examples.tex
  tectonic results/2026-11-26_look/unseen_ucf/examples_private/unseen_examples.tex
The folder holds stills of real footage: it stays out of git (**/examples_private/ is ignored).
"""
import argparse
import json
import pathlib

WHY = {
    "never reached the checker": "the skeleton stage sent no window of this video to the video-language model",
    "quick look said no": "the video-language model's quick answer stayed under 0.2, so there was no second look",
    "second look below the line": "the second look was asked, and its score stayed under the alarm line",
}


def esc(s):
    return str(s).replace("\\", "/").replace("_", r"\_").replace("%", r"\%").replace("&", r"\&").replace("#", r"\#")


def num(x, nd=2):
    return "none" if x is None else f"{x:.{nd}f}"


def block(r, line):
    head = (rf"\texttt{{{esc(r['video'])}}} \quad stills from {r['t0']:g}--{r['t1']:g} s of a {r['seconds']:.0f} s video"
            if r.get("sheet") else rf"\texttt{{{esc(r['video'])}}}")
    if not r.get("sheet"):
        return [r"\begin{minipage}{\linewidth}", head + r"\\", r"\emph{(video could not be read)}", r"\end{minipage}",
                r"\vspace{8pt}", ""]
    if r["group"] == "missed" and r["score"] < 0:
        nums = (rf"No score (alarm line {line:.2f}). Missed because {WHY[r['reason']]}. The stills are from the "
                r"window with the highest skeleton score.")
    elif r["group"] == "missed":
        nums = (rf"Highest score {r['score']:.2f} (alarm line {line:.2f}). Missed because {WHY[r['reason']]}. "
                rf"Quick answer in this window: {num(r['quick'])}.")
    else:
        nums = rf"Score {r['score']:.2f} (alarm line {line:.2f}). Quick answer in this window: {num(r['quick'])}."
    return [r"\begin{minipage}{\linewidth}", head + r"\\", r"{\small " + nums + r"}\\[2pt]",
            rf"\includegraphics[width=\linewidth]{{{r['sheet']}}}", r"\end{minipage}", r"\vspace{8pt}", ""]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--name", default="unseen_examples")
    ap.add_argument("--dataset", default="UCF-Crime")
    a = ap.parse_args()
    d = pathlib.Path(a.dir)
    F = json.load(open(d / "facts.json"))
    S, V, line = F["summary"], F["videos"], F["line"]
    classes = [c for c in S if c != "normal"]
    tot = sum(S[c]["videos"] for c in classes)
    hit = sum(S[c]["caught"] for c in classes)
    L = [r"\documentclass[10pt,a4paper]{article}", r"\usepackage[margin=1.6cm]{geometry}", r"\usepackage{graphicx}",
         r"\usepackage{booktabs}", r"\setlength{\parindent}{0pt}", r"\setlength{\parskip}{4pt}", r"\begin{document}",
         rf"{{\Large\bfseries What the new model caught and missed on videos it has never seen ({esc(a.dataset)})}}", "",
         rf"System: {esc(F['label'])} (\texttt{{{esc(F['pipeline'])}}}). Its alarm line, {line:.2f}, was set on our own "
         rf"validation data for {F['budget']:g} false alarms per camera-day; nothing was trained, chosen or tuned on "
         rf"these videos. A video counts as caught when one 4-second window scores at or above the line. "
         rf"It caught {hit} of {tot} incident videos and flagged {S['normal']['flagged']} of "
         rf"{S['normal']['videos']} normal videos.", "",
         r"\begin{tabular}{lrrrrrr}", r"\toprule",
         r" & & & & \multicolumn{3}{c}{Why missed} \\", r"\cmidrule(l){5-7}",
         r"Class & Videos & Caught & Missed & Not sent to the checker & Quick look no & Second look no \\",
         r"\midrule"]
    for c in classes:
        t = S[c]
        L.append(f"{esc(c)} & {t['videos']} & {t['caught']} & {t['missed']} & {t['never reached the checker']} & "
                 f"{t['quick look said no']} & {t['second look below the line']} \\\\")
    L += [r"\bottomrule", r"\end{tabular}", "",
          r"\textbf{How the examples were picked.} By a fixed rule, not by eye: in each class the "
          rf"{F['per_class']} lowest-numbered videos that were caught and the {F['per_class']} lowest-numbered that "
          r"were missed, and every normal video that was flagged.", "",
          r"\textbf{What the stills show.} Three stills from one 4-second window, with the time in the corner. For a "
          r"caught or flagged video it is the window with the highest score, the one that raises the alarm. For a "
          r"missed video it is the window that came closest to an alarm. The dataset gives no incident times for "
          r"these videos, so the stills of a missed video may not show the incident itself.", "",
          r"\textbf{Numbers.} The score is the read-out's probability of an incident after the second look. The quick "
          r"answer is the video-language model's first answer, $P(\mathrm{yes})$, to the snatching question; the "
          r"second look is asked only where it is 0.2 or more.", "",
          r"Faces are blurred. Private: stills of real footage, not for sharing or for the repository."]
    for c in classes:
        t = S[c]
        L += [r"\newpage", rf"\section*{{{esc(c)}: caught {t['caught']} of {t['videos']}}}"]
        for group, title in (("caught", "Caught"), ("missed", "Missed")):
            rows = [r for r in V if r["klass"] == c and r["group"] == group]
            n_all = t["caught"] if group == "caught" else t["missed"]
            if n_all == 0:
                L += [rf"\subsection*{{{title}: none}}", ""]
                continue
            L += [rf"\subsection*{{{title} ({len(rows)} of {n_all} shown)}}"]
            if not rows:
                L += ["None shown.", ""]
            for r in rows:
                L += block(r, line)
    rows = [r for r in V if r["group"] == "flagged"]
    L += [r"\newpage", rf"\section*{{Normal videos flagged: {S['normal']['flagged']} of {S['normal']['videos']}}}",
          r"These are the false alarms: nothing is labelled as an incident in these videos.", ""]
    if not rows:
        L += ["None.", ""]
    for r in rows:
        L += block(r, line)
    L.append(r"\end{document}")
    (d / f"{a.name}.tex").write_text("\n".join(L) + "\n")
    print(f"{len(V)} videos -> {d / (a.name + '.tex')}")


if __name__ == "__main__":
    main()
