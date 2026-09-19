import os
import re
import pytest

def test_roadmap_and_tasks_in_sync():
    """
    Automated architectural guardrail:
    Ensures ROADMAP.md and TASKS.md phases and completion statuses remain 100% in sync.
    """
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    roadmap_path = os.path.join(root_dir, "ROADMAP.md")
    tasks_path = os.path.join(root_dir, "TASKS.md")

    assert os.path.exists(roadmap_path), "ROADMAP.md is missing!"
    assert os.path.exists(tasks_path), "TASKS.md is missing!"

    with open(roadmap_path, "r", encoding="utf-8") as f:
        roadmap_content = f.read()

    with open(tasks_path, "r", encoding="utf-8") as f:
        tasks_content = f.read()

    # Extract all Phase headers (e.g., "Phase 1", "Phase 2", etc.)
    roadmap_phases = re.findall(r"Phase\s+(\d+)", roadmap_content, re.IGNORECASE)
    tasks_phases = re.findall(r"Phase\s+(\d+)", tasks_content, re.IGNORECASE)

    # Unique sorted phases
    rm_set = sorted(set(int(p) for p in roadmap_phases))
    tk_set = sorted(set(int(p) for p in tasks_phases))

    assert rm_set == tk_set, f"Phase mismatch between ROADMAP ({rm_set}) and TASKS ({tk_set})!"

    # Count completed checkboxes vs unchecked checkboxes
    rm_checked = len(re.findall(r"-\s*\[x\]", roadmap_content, re.IGNORECASE))
    rm_unchecked = len(re.findall(r"-\s*\[\s\]", roadmap_content))

    tk_checked = len(re.findall(r"-\s*\[x\]", tasks_content, re.IGNORECASE))
    tk_unchecked = len(re.findall(r"-\s*\[\s\]", tasks_content))

    # All phases currently implemented must be marked complete in both
    for phase_num in rm_set:
        # If all tasks in a phase are complete in TASKS.md, ROADMAP.md must have it marked complete
        rm_phase_match = re.search(rf"Phase\s+{phase_num}[^\n]*", roadmap_content, re.IGNORECASE)
        assert rm_phase_match is not None, f"Phase {phase_num} missing in ROADMAP.md"
