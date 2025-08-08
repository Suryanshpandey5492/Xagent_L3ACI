import subprocess

def run_xagent(task: str):
    cmd = [
        "python3", "XAgent/run.py",
        "--task", task,
        "--config-file", "XAgent/assets/config.yml"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout
