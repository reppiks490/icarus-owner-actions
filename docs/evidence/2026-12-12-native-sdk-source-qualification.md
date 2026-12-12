# MFFU native source qualification — 2026-12-12

The packaged AddOn and durable-spool helper match the exact sources that compiled successfully against the installed NinjaTrader SDK outside the application. Native Editor compilation, loading this build, and a current MFFU-issued practice session remain **NOT_YET_TESTED**. This evidence does not establish account qualification or trading readiness.

## Pinned source

| Artifact | Identity |
|---|---|
| Immutable source tree | `d7b2827fd9de7225141b3c27ba99cd5dc24401ce` |
| Native source ZIP SHA-256 | `045D6710EFDAFF757F7A90A15F279275AB5CB88E008570A57566E20104EDFBCA` |
| `IcarusMffuBridge.cs` SHA-256 | `3AAB68117B0AE46D542DC3B53C6A0A73F57DDF3F7788E31FBE6668C54BF6DA8B` |
| `MffuLifecycleSpool.cs` SHA-256 | `DCE00D7666805FBD76CE074D154B61C22122B551B49F388C3F064F50764E9377` |

The native comparison at **2026-12-12 04:14:43 UTC** read the two ZIP members and matched their bytes against the offline SDK compilation inputs. It also found the installed AddOn still had a different hash and the required helper was absent. The earlier installed-file inventory at **02:03:27 UTC** recorded the same mismatch.

## Compilation and remaining proof

The offline compiler run recorded at **02:07:23 UTC** exited **0**. Compiler version: `14.8.10001.0`. It emitted warning **CS1685** because the native project references defined `System.ObsoleteAttribute` in multiple assemblies. Source hashes remained unchanged. A later provenance check resolved all 25 declared references; it did not rerun compilation.

| Check | Result |
|---|---|
| Packaged C# bytes match SDK compilation inputs | PASS |
| Offline full AddOn/helper SDK compilation | PASS, with CS1685 warning |
| Installed sources match the package | FAIL: different AddOn; helper absent |
| NinjaScript Editor compilation of this build | NOT_YET_TESTED |
| Exact build loaded in NinjaTrader | NOT_YET_TESTED |
| ICARUS reads the same current MFFU-issued session | NOT_YET_TESTED |
| Overall MFFU connection qualification | NOT_YET_TESTED |

No native installation, reload, restart, account change or order occurred in this comparison. Order dispatch remained disabled.

## Next gates

1. Complete source integration and obtain explicit approval before installing or changing the running native application.
2. Install the pinned sources, compile them in NinjaScript Editor, and prove the exact build loaded.
3. Correlate ICARUS with the same current MFFU-issued practice session, keeping account details private. Generic Sim101 evidence alone cannot establish this link.
4. Complete the separately authorized simulation order lifecycle, position reconciliation and risk qualification before claiming trading readiness.

## Evidence identities

These hashes identify the retained evidence records; the private records are not reproduced here.

| Record | SHA-256 |
|---|---|
| Source qualification receipt | `704DFE5FFB53365AF8D042DD6F1A3566352195653D64D0D87B4257E454E6D896` |
| Native archive comparison | `A727B827621710E17119E365011DAD6372A0E39AC69C02F51701F34E11211F98` |
| SDK compiler result | `7F7AD7FD486F972114641330806331462147D9CEE25C9A32CB805417D00B8689` |
| Reference provenance | `36A6EC3374D993CE2952E4029329EFA3351BC36F0171B9CA4A5E97D6367F8A09` |
| Earlier installed-file inventory | `34A0EA60DD71861B5ACE5D224AC2A7B5FFCF94CAB4D0C4096B096C58F56DD857` |
