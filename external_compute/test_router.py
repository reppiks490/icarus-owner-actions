import unittest
from external_compute.router import plan, verify_run

HEAD = "a"*40
TASK = {"id":"test-1","kind":"source_test","profile":"router-unit","repo":"reppiks490/icarus-owner-actions","head":HEAD,"classification":"public","ram_mib":2048}
PROVIDER = {"visibility":"public","standard_runner":True,"policy_verified":True,"max_cost_cents":0,"approved_profiles":["router-unit"],"repo":TASK["repo"],"head":HEAD}
LOCAL = {"available_mib":5000,"commit_headroom_mib":6000,"disk_free_mib":20000,"active_heavy_jobs":0,"fresh":True}

class RouterTests(unittest.TestCase):
    def test_free_hosted_source_test(self):
        self.assertEqual(plan(TASK, PROVIDER, LOCAL)["route"],"github-hosted")
    def test_private_or_unknown_repo_fails_closed(self):
        for v in ("private","unknown"):
            self.assertEqual(plan(TASK,{**PROVIDER,"visibility":v},LOCAL)["route"],"blocked")
    def test_cost_fails_closed(self):
        self.assertEqual(plan(TASK,{**PROVIDER,"max_cost_cents":1},LOCAL)["route"],"blocked")
    def test_boolean_cost_is_not_zero(self):
        self.assertEqual(plan(TASK,{**PROVIDER,"max_cost_cents":False},LOCAL)["route"],"blocked")
    def test_unverified_runner(self):
        self.assertEqual(plan(TASK,{**PROVIDER,"policy_verified":False},LOCAL)["route"],"blocked")
    def test_private_payload_not_exported(self):
        self.assertEqual(plan({**TASK,"classification":"private"},PROVIDER,LOCAL)["route"],"blocked")
    def test_unknown_profile(self):
        self.assertEqual(plan({**TASK,"profile":"shell"},PROVIDER,LOCAL)["route"],"blocked")
    def test_no_arbitrary_command(self):
        self.assertEqual(plan({**TASK,"command":"whoami"},PROVIDER,LOCAL)["route"],"blocked")
    def test_head_mismatch(self):
        self.assertEqual(plan({**TASK,"head":"b"*40},PROVIDER,LOCAL)["route"],"blocked")
    def test_stale_local_telemetry(self):
        self.assertEqual(plan({**TASK,"kind":"local_runtime"},PROVIDER,{**LOCAL,"fresh":False})["route"],"defer")
    def test_local_active_job_is_preserved(self):
        self.assertEqual(plan({**TASK,"kind":"local_runtime"},PROVIDER,{**LOCAL,"active_heavy_jobs":1})["route"],"defer")
    def test_local_reserve(self):
        self.assertEqual(plan({**TASK,"kind":"local_runtime"},PROVIDER,{**LOCAL,"available_mib":4000})["route"],"defer")
    def test_local_runtime_ready_not_dispatched(self):
        r=plan({**TASK,"kind":"local_runtime"},PROVIDER,LOCAL)
        self.assertEqual(r["route"],"local-ready")
        self.assertFalse(r["execution_authorized"])
    def test_unverified_inference_never_falls_back(self):
        self.assertEqual(plan({**TASK,"kind":"hosted_inference"},PROVIDER,LOCAL)["route"],"blocked")
    def test_exact_run_success(self):
        r={"head_sha":HEAD,"repository":TASK["repo"],"profile":"router-unit","status":"completed","conclusion":"success","run_id":123}
        self.assertTrue(verify_run(TASK,r))
        for key,value in (("head_sha","b"*40),("conclusion","skipped"),("status","in_progress"),("profile","other"),("repository","other/repo"),("run_id",True)):
            self.assertFalse(verify_run(TASK,{**r,key:value}))
    def test_untrusted_task_id(self):
        self.assertEqual(plan({**TASK,"id":"../escape"},PROVIDER,LOCAL)["route"],"blocked")
    def test_malformed_memory(self):
        self.assertEqual(plan({**TASK,"kind":"local_runtime"},PROVIDER,{**LOCAL,"available_mib":True})["route"],"defer")

    def test_native_windows_profile_has_a_real_adapter(self):
        task={**TASK,"id":"pc-native-485","profile":"windows-native-contracts","repo":"reppiks490/Icarus","head":"5eed06594c3556f027ecdd5c50b3ec7ad297cd7c"}
        policy={**PROVIDER,"repo":task["repo"],"head":task["head"],"approved_profiles":[task["profile"]]}
        self.assertEqual(plan(task,policy,LOCAL)["route"],"github-hosted")
    def test_undeployed_build_profile_is_not_routable(self):
        task={**TASK,"kind":"source_build","profile":"public-source-build"}
        policy={**PROVIDER,"approved_profiles":[task["profile"]]}
        self.assertEqual(plan(task,policy,LOCAL)["route"],"blocked")
    def test_native_profile_cannot_be_redirected(self):
        task={**TASK,"profile":"windows-native-contracts"}
        self.assertEqual(plan(task,{**PROVIDER,"approved_profiles":[task["profile"]]},LOCAL)["route"],"blocked")
    def test_native_profile_requires_the_reviewed_source_head(self):
        task={**TASK,"profile":"windows-native-contracts","repo":"reppiks490/Icarus"}
        self.assertEqual(plan(task,{**PROVIDER,"repo":task["repo"],"approved_profiles":[task["profile"]]},LOCAL)["route"],"blocked")
    def test_source_build_cannot_reuse_test_adapter(self):
        self.assertEqual(plan({**TASK,"kind":"source_build"},PROVIDER,LOCAL)["route"],"blocked")

if __name__=="__main__":
    unittest.main()
