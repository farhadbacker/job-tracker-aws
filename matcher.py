"""Keyword matching between a job description and a resume.

Plain Python on purpose, so the same file can run inside AWS Lambda later.
"""
import re

SKILLS = [
    "aws", "ec2", "s3", "iam", "vpc", "rds", "lambda", "efs", "ebs", "cloudwatch",
    "route 53", "linux", "git", "github actions", "jenkins", "ci/cd", "docker",
    "kubernetes", "terraform", "ansible", "prometheus", "grafana", "python", "bash",
    "java", "javascript", "node.js", "sql", "postgresql", "mysql", "networking",
]


def find_skills(text):
    text = " ".join(text.lower().split())
    return {s for s in SKILLS
            if re.search(rf"(?<![a-z0-9]){re.escape(s)}(?![a-z0-9])", text)}


def match(job_description, resume_text):
    """Return (score, missing). Score is None if the job lists no known skills."""
    wanted = find_skills(job_description)
    if not wanted:
        return None, []
    missing = sorted(wanted - find_skills(resume_text))
    return round(100 * (len(wanted) - len(missing)) / len(wanted)), missing
