"""Seeing the Warning Signs: privacy-preserving harassment-precursor detection in CCTV.

Pipeline stages (see docs/README in the repo root):
  1+2. pose_extract  - detect, track and estimate 17 COCO keypoints per person (no pixels kept)
  3.   features      - hand-crafted pairwise interaction features (following, contact, encirclement)
       windows       - turn tracks into per-window graphs (people = nodes, nearby pairs = edges)
       models        - interaction GNN and MIL scorer
  4.   verifier      - (later) video-language model on flagged clips
  eval metrics       - AUC, AP, false alarms per camera-day, recall at a false-alarm budget
"""

COCO_KEYPOINTS = [
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
    "left_wrist", "right_wrist", "left_hip", "right_hip",
    "left_knee", "right_knee", "left_ankle", "right_ankle",
]
KP = {name: i for i, name in enumerate(COCO_KEYPOINTS)}

BEHAVIOURS = ["following", "blocking", "grabbing", "surrounding", "snatching", "fleeing"]
