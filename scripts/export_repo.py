"""Copy the files the report cites into a clean folder for the public repo.

Usage: export_repo.py OUT_DIR

Leaves out: raw SEC downloads (data/raw), the original bank decks and anything built
from them (data/sec_*, review/originals, review/blind, review/ib_*_pack.html,
review/score.html, review/index.html), mock and smoke runs, the unrun energy task,
internal notes, .env and the venv. Local home paths in tracebacks are replaced
with /Users/USER.
"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INCLUDE = [
    "harness", "config", "prompts", "tests", "requirements.txt",
    # PPT study
    "data/task_files_ib", "data/gold",
    "results/ib_pilot", "results/ib_stop_ctrl", "results/ib_stop_notice",
    "review/human_scores.json", "review/blind_key.json", "review/blind_meta.json",
    "review/score_template.html", "review/RUBRIC.md",
    "report/human_eval_summary.md", "report/per_deck_scores.md", "report/figures",
    # calculation questions (section 2.1)
    "data/task_files", "data/task_files_l2", "data/task_files_l3", "data/task_files_l4",
    "data/task_files_l5", "data/task_files_chart", "data/task_files_cov", "data/task_files_err2",
    "data/task_files_drift", "data/task_files_deliver",
    "results/pilot", "results/l2_calib", "results/l3_calib", "results/l4_pass1", "results/l5_pass1",
    "results/chart_pilot", "results/cov_pilot_v1_ambiguous", "results/cov_pilot_v2",
    "results/err2_pilot", "results/drift_pilot", "results/deliver_pilot",
    "report/tables.md", "report/tables.json",
]
SKIP_SCRIPTS = {
    "build_ppt_review.py",      # names the banks
    "build_ib_pack_page.py",    # renders the original bank pages
    "export_repo.py",
    "energy_brief.py", "energy_tasks.py", "grade_energy.py", "ref_energy.py",
}
SKIP_NAMES = {"__pycache__", ".DS_Store"}
TEXT_EXT = {".json", ".jsonl", ".md", ".txt", ".py", ".html", ".csv"}
HOME = os.path.expanduser("~")


def ignore(_, names):
    return [n for n in names if n in SKIP_NAMES or n.startswith("~$")]


def scrub(path):
    if os.path.splitext(path)[1] not in TEXT_EXT:
        return
    s = open(path, encoding="utf-8", errors="surrogateescape").read()
    if HOME in s:
        open(path, "w", encoding="utf-8", errors="surrogateescape").write(s.replace(HOME, "/Users/USER"))


def main(out):
    if os.path.exists(out):
        sys.exit(f"{out} exists; remove it first")
    os.makedirs(out)
    for rel in INCLUDE:
        src, dst = os.path.join(ROOT, rel), os.path.join(out, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isdir(src):
            shutil.copytree(src, dst, ignore=ignore)
        else:
            shutil.copy2(src, dst)
    os.makedirs(os.path.join(out, "scripts"))
    for n in sorted(os.listdir(os.path.join(ROOT, "scripts"))):
        if n.endswith(".py") and n not in SKIP_SCRIPTS:
            shutil.copy2(os.path.join(ROOT, "scripts", n), os.path.join(out, "scripts", n))
    shutil.copy2(os.path.join(ROOT, "report", "repo_README.md"), os.path.join(out, "README.md"))
    report = open(os.path.join(ROOT, "report", "feishu_draft.md")).read()
    report = report.replace("[图 1]", "![图 1 核心指标](report/figures/fig1_key_metrics.png)")
    report = report.replace("[图 2]", "![图 2 扣分来源](report/figures/fig2_penalty_source.png)")
    report = report.replace("[仓库链接]", "本仓库")
    open(os.path.join(out, "REPORT.md"), "w").write(report)
    for d, _, files in os.walk(out):
        for f in files:
            scrub(os.path.join(d, f))


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
