"""Fail-closed compute routing; pure planning, no execution or network authority.

Provider inputs MUST be independently verified control-plane observations, never
claims supplied by an untrusted task. The receipt checker checks identity and
status of records retrieved from the authenticated GitHub API, not signatures.
"""
import re

TASK_KEYS = frozenset(("id","kind","profile","repo","head","classification","ram_mib"))
REPOS = frozenset(("reppiks490/icarus-owner-actions","reppiks490/Icarus","reppiks490/Icarus-engine"))
PROFILES = frozenset(("router-unit","windows-native-contracts"))
NATIVE_HEAD = "5eed06594c3556f027ecdd5c50b3ec7ad297cd7c"
SHA = re.compile(r"[0-9a-f]{40}", re.ASCII)
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", re.ASCII)

def integer(value, minimum=0, maximum=1_000_000):
    return type(value) is int and minimum <= value <= maximum

def decision(route, reason):
    return dict(route=route,reason=reason,execution_authorized=False,
                paid_fallback_authorized=False,production_authorized=False)

def valid_task(task):
    return (isinstance(task,dict) and set(task)==TASK_KEYS
            and isinstance(task["id"],str) and bool(ID.fullmatch(task["id"]))
            and isinstance(task["repo"],str) and task["repo"] in REPOS
            and isinstance(task["head"],str) and bool(SHA.fullmatch(task["head"]))
            and isinstance(task["kind"],str)
            and isinstance(task["profile"],str)
            and isinstance(task["classification"],str)
            and task["classification"] in ("public","private","local")
            and integer(task["ram_mib"],1,65536))

def profile_supported(task):
    return task["kind"]=="source_test" and (
        (task["profile"]=="router-unit" and task["repo"]=="reppiks490/icarus-owner-actions")
        or (task["profile"]=="windows-native-contracts" and task["repo"]=="reppiks490/Icarus" and task["head"]==NATIVE_HEAD))

def plan(task, provider, local):
    if not valid_task(task):
        return decision("blocked","invalid task schema")
    kind=task["kind"]
    if kind=="local_runtime":
        if not isinstance(local,dict) or local.get("fresh") is not True:
            return decision("defer","fresh local resource observation required")
        required={"available_mib","commit_headroom_mib","disk_free_mib","active_heavy_jobs"}
        if not all(integer(local.get(k)) for k in required):
            return decision("defer","invalid resource observation")
        if (local["active_heavy_jobs"]!=0
            or local["available_mib"]<max(4608,task["ram_mib"]+1536)
            or local["commit_headroom_mib"]<task["ram_mib"]+2048
            or local["disk_free_mib"]<8192):
            return decision("defer","preserve existing workloads and reserve")
        return decision("local-ready","resource eligibility only; owner gate still required")
    if kind not in ("source_test","source_build"):
        return decision("blocked","no verified execution adapter for task kind")
    if task["classification"]!="public" or not profile_supported(task):
        return decision("blocked","unapproved export or job profile")
    if not isinstance(provider,dict):
        return decision("blocked","missing verified provider policy")
    approved=provider.get("approved_profiles")
    if (provider.get("visibility")!="public"
        or provider.get("standard_runner") is not True
        or provider.get("policy_verified") is not True
        or not integer(provider.get("max_cost_cents"),0,0)
        or not isinstance(approved,list)
        or task["profile"] not in approved
        or provider.get("repo")!=task["repo"]
        or provider.get("head")!=task["head"]):
        return decision("blocked","exact free public standard runner not established")
    return decision("github-hosted","eligible public source CI; bounded allowlisted workflow only")

def verify_run(task, record):
    """Identity/status predicate for trusted API records, not evidence of deployment."""
    return bool(valid_task(task) and task["classification"]=="public"
                and profile_supported(task)
                and isinstance(record,dict)
                and record.get("head_sha")==task["head"]
                and record.get("repository")==task["repo"]
                and record.get("profile")==task["profile"]
                and record.get("status")=="completed"
                and record.get("conclusion")=="success"
                and integer(record.get("run_id"),1,10**15))
