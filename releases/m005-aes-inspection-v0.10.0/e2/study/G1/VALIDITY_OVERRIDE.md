# Post-run validity correction: G1 is not an admitted mechanism study

2026-09-28. This correction supersedes any scientific interpretation of `results/summary.json`; that file retains the actual native numeric comparisons and is not deleted or silently rewritten.

All eight native jobs completed. All compared stored U/RF values agreed exactly. HOWEVER, the sanitized child environment omitted `DBG_R1B_PEQ_CAPREF=1`. In the historical source, line 7184 is the only assignment enabling the CAP_REF branch; `DBG_R1B_PEQ_CAPREF_RAMP=1` does not enable the containing branch. The default is false. The original plan required mechanism admission before interpretation; this implementation check was missed.

Responsibility: the new runner's explicit environment reconstruction omitted the parent branch switch. This is an E2 preparation/configuration error, not evidence that the intended state-ownership treatment has no effect. Historical runners may have relied on inherited variables; no historical behavior is inferred from this new error.

FINAL_G1_CLASSIFICATION = INELIGIBLE_MECHANISM_NOT_ACTIVATED

These results must not appear in a manuscript as a valid CAP_REF negative comparison, a repair effect, successful mechanism verification, or complete host closure. G0 confirmed compilation and a short solver path with this same inactive parent branch; it did not admit the intended CAP_REF mechanism. No cause of the historical runtime stall has been established.

The eight outputs and both G0 solves remain preserved as technical attempts. Source and runtime hashes remain unchanged. Native output equality is merely an observation under the mistakenly inactive configuration.

The initial G1 budget is exhausted. An asynchronous user question requests a separately frozen correction batch (up to two short checks and eight formal runs, each 600 s). No additional host solve is launched pending that decision. G2, a separately bounded standalone kernel diagnostic panel with the parent switch explicit, may be prepared and checked without claiming G1 closure.
