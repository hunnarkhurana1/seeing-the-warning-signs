"""Plain PDF source (LaTeX) for the stills of render_missed.py: one block per missed incident, grouped by reason.

  python scripts/missed_report.py --dir results/2026-11-25_missed/examples_private     # writes missed_incidents.tex
  tectonic results/2026-11-25_missed/examples_private/missed_incidents.tex
The folder holds stills of real footage: it stays out of git (**/examples_private/ is ignored).
"""
import argparse
import json
import pathlib

PARTS = {"validation": "ExtrAnom validation", "test": "ExtrAnom test", "theft": "Snatch 1.0 theft clip"}
NOTES = {
    "never sent: no pair": "The skeleton stage found no two people (or person and vehicle) together in any window, "
                           "and the lone-person branch did not send the clip, so the video-language model never saw it.",
    "never sent: pair below gate": "A pair was scored, but below the gate, so the video-language model never saw it.",
    "new question said no": "The video-language model saw it, but its answer to the snatching question stayed "
                            "below the alarm line.",
    "old question vetoed": "The snatching question passed the alarm line, but the general question (the second "
                           "opinion) stayed below it.",
}


def esc(s):
    return str(s).replace("\\", "/").replace("_", r"\_").replace("%", r"\%").replace("&", r"\&").replace("#", r"\#")


def num(x):
    return "none" if x is None else f"{x:g}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--name", default="missed_incidents")
    a = ap.parse_args()
    d = pathlib.Path(a.dir)
    F = json.load(open(d / "facts.json"))
    inc = F["incidents"]
    L = [r"\documentclass[10pt,a4paper]{article}", r"\usepackage[margin=1.6cm]{geometry}", r"\usepackage{graphicx}",
         r"\usepackage{booktabs}", r"\setlength{\parindent}{0pt}", r"\setlength{\parskip}{4pt}", r"\begin{document}",
         r"{\Large\bfseries Incidents the current setup misses}", "",
         rf"Pipeline {esc(F['pipeline'])}, alarm line {F['line']:g} (30 false alarms per camera-day, following left "
         r"out). Stills are spread evenly over each incident; the time is in the corner; faces are blurred. "
         r"Private: stills of real footage, not for sharing or for the repository.", "",
         r"\begin{tabular}{lrrrrrr}", r"\toprule",
         r"Set & Incidents & Caught & No pair & Pair below gate & New question no & Old question veto \\", r"\midrule"]
    for part, t in F["summary"].items():
        L.append(f"{PARTS.get(part, part)} & {t['incidents']} & {t['caught']} & {t['never sent: no pair']} & "
                 f"{t['never sent: pair below gate']} & {t['new question said no']} & {t['old question vetoed']} \\\\")
    L += [r"\bottomrule", r"\end{tabular}", "",
          r"Numbers under each incident: the highest skeleton score of any window ($-10$ = no pair; the gate is "
          r"0.18), the highest answer $P(\mathrm{yes})$ to the new (snatching) question, and the highest answer to "
          r"the old (general) question on windows where the new question passed the line. ``none'' = never asked."]
    for reason, note in NOTES.items():
        rows = [r for r in inc if r["reason"] == reason]
        if not rows:
            continue
        L += [r"\newpage", rf"\section*{{{esc(reason[0].upper() + reason[1:])} ({len(rows)})}}", note, ""]
        rows.sort(key=lambda r: (list(PARTS).index(r["part"]) if r["part"] in PARTS else 9, r["behaviour"], r["video"]))
        for r in rows:
            head = (rf"\textbf{{{esc(r['behaviour'].replace('_', ' '))}}} \quad {PARTS.get(r['part'], r['part'])} "
                    rf"\quad \texttt{{{esc(r['video'])}}} \quad {r['seconds']:g} s")
            nums = (rf"skeleton {num(r['skeleton_max'])}, new question {num(r['new_max'])}, "
                    rf"old question {num(r['old_max'])}")
            body = (rf"\includegraphics[width=\linewidth]{{{r['sheet']}}}" if r.get("sheet")
                    else r"\emph{(video could not be read)}")
            L += [r"\begin{minipage}{\linewidth}", head + r"\\", r"{\small " + nums + r"}\\[2pt]", body,
                  r"\end{minipage}", r"\vspace{10pt}", ""]
    L.append(r"\end{document}")
    (d / f"{a.name}.tex").write_text("\n".join(L) + "\n")
    print(f"{len(inc)} incidents -> {d / (a.name + '.tex')}")


if __name__ == "__main__":
    main()
