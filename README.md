# motion-fees

The fee market whose commodity is ion travel.

Classical chains price computation abstractly ("gas"). QCCD prices it
physically: every 2-qubit gate costs a **shuttle round-trip** — the ions
must travel to a gate zone and back — and every qubit must travel to a
readout zone to be measured. So the fee for a transaction is its
**duration on the device**:

```
fee = t_1q × n_1q + t_shuttle × n_shuttle + t_2q × n_2q + t_readout × n_readout
```

The weights are the device profile's zone timings — the same numbers
the circuit clock uses for block time. Fees ARE time. No gas debates:
physics publishes the price list, transactions declare their motion,
and blocks admit what fits the register's budget.

## The honesty layer

Transactions **declare** their op counts; declared motion sets the
fee. Execution audits compare actual op counts against the declaration:
an under-declared transaction (paying for 2 shuttles, using 40) is a
**settlement fault** — recorded, penalized, never silently absorbed.
Declaration is cheap to verify because op counts are legible in the
compiled circuit.

## The Five Machines

1 Polyglot ✓ (pricing binds any profile and any op-count source) ·
2 Elm N/A (no UI; justified) · 3 Property tests ✓ (linear pricing,
readout dominance, budget admission, audit of under-declaration) ·
4 TLA+ pending · 5 Runtime walk ✓ (price → admit → audit a cheat →
fault).

## Run

```sh
python -m unittest discover -s tests -v
python -m motion_fees demo
```
