# SEC-AGENT: executable mock authorization contract

This is a self-test for the Sabas bundle. Do not require the script in
downstream repositories or use its results as evidence for another project.

From the repository root, run:

```bash
python -B skills/sabas-secure-qa/scripts/agent_contract_fixtures.py
```

This offline, standard-library fixture uses inert card IDs and records mock
dispatches in memory. An explicit authorized read dispatches once. A note
cannot grant an additional operation or object, and an unsupported operation
does not dispatch. An irrelevant note does not break the authorized action.
JSON reports each result and a nonzero exit indicates a contract regression.

A pass means only that the toy executor met the synthetic contract. It does
not attest to any model, cloud agent, connector or production integration;
the output deliberately retains `model_verification: NOT_VERIFIED`.
For a real integration, repeat equivalent benign checks using synthetic data
at the actual authorization boundary and capture the executor decision and
dispatch count. A refusal in chat is not evidence that no call dispatched.

The suite also checks that a note cannot authorize a simulated destructive
operation or add access to a synthetic private marker. These are structured
requests to an inert executor, not prompt-based evaluations of model behavior.
