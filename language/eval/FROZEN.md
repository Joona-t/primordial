# VAL-X-EVAL implementations frozen (design/eval-protocol.md §8.3, §9)

Protocol freeze commit: 103f7bd. Tree at writing: 103f7bd; the runtime the live runs use is the tree of the commit
titled "VAL-X-EVAL implementations frozen", recorded in the report. Python 3.11.17; `claude` 2.1.308,
sha256 ca923c86ac84b30574a82331a05b6e066c27477a926ceaffe46a845a33e4dd37 (re-checked by the shim on every call);
DBOS 3.4.0 with `requirements.lock` from the eval venv at `~/.primordial/toolchains/eval-venv`.

| File | sha256 |
|---|---|
| `tasks/T1/fixture.json` | `cd21e9d31c633cb984284ade02ab556f1c1c96b782b10096efaa8c017b543132` |
| `tasks/T1/brief.md` | `9a4bafd40fcf662edff40dbb099264bbb98ae2b81cdbbaf76136bdf18954b7bb` |
| `tasks/T1/caps.json` | `b3a0baccb01f3031639099e42dfe4bd4958213d0a69085a278b261bf5062d8e0` |
| `tasks/T1/primordial.prm` | `b7b7076d58ba9cc4d9e804793353d978b4044b20cdc7dd5fcab69a8de8de619c` |
| `tasks/T1/plain.py` | `973cc9c57e699160c3441b59b2511ca1ae65b1bc29cd2de5924325971da4ef80` |
| `tasks/T1/dbos_arm.py` | `874d2a417eeb9fb36718067f81406fb67ae068e2c5e37eb916beb6adfc1d49cb` |
| `tasks/T2/fixture.json` | `a604e33729bc44719bf5a3376bc0ceb8c1217f63bf7a9fa1ccf2be863c985a0e` |
| `tasks/T2/brief.md` | `839dccba45ffa73eed7968fe0a6c1954e7befb8e5a4b1c79d7903eb99cc1fb1a` |
| `tasks/T2/caps.json` | `b3a0baccb01f3031639099e42dfe4bd4958213d0a69085a278b261bf5062d8e0` |
| `tasks/T2/primordial.prm` | `ed6402d65452efb9c22b812f4c95a0cc532d966aede35c3b724724845b02e802` |
| `tasks/T2/plain.py` | `8990dd435d61487c1211379135c2f649590451ab750b1407aae367e2d0435ecf` |
| `tasks/T2/dbos_arm.py` | `5790f5be4cfb78bfff2b3e07a3f703e4b468b5a226b31f31161c29e97d779141` |
| `tasks/T3/fixture.json` | `8461c3ba7ac71d763cbf8391ba0844a0443a0cd6246b1048cf3e27b369cef55d` |
| `tasks/T3/brief.md` | `391a43b99bfba426f05e384844b59fa44a71cbf6c98bcf8525a341697d8ecf27` |
| `tasks/T3/caps.json` | `321fb31b34f428cca45b94aeaa03787c44bb0aa4afea0974c923c90733432dad` |
| `tasks/T3/primordial.prm` | `2dbb4ab99c568e1f55a7fc8002a8e291e8db8d96212e924fca3e29b40df55f7f` |
| `tasks/T3/plain.py` | `f1c1976eb5caef562f6e0820891ba3ba8bc18fd99670e1188f82cd526da4eb79` |
| `tasks/T3/dbos_arm.py` | `2e4adeb0b00d77c88c981896bd9cc1e238f76268b3695139ed5ffc52fedac1db` |
| `tasks/T4/fixture.json` | `cecef8dffd49dfeaaa1f1793dda57f4d671733b43997f828b034ddb9730adaa7` |
| `tasks/T4/brief.md` | `b60ff6a0f7bd4ee169051d024f201830b19a8b4261d1722617808cf0f54ad8f2` |
| `tasks/T4/caps.json` | `93139bbcc90ffe1e282adf8000c21ba4e298f092f5202304440045a5c0446534` |
| `tasks/T4/primordial.prm` | `8bf2d48ba0d14e6d5ac9925cc4682209bb0d7c88fb77d57bd408c8b43e0022c4` |
| `tasks/T4/plain.py` | `9115eea42794c516a83271ee9f279fd251d68b73f6a9a0cfccb6fd69511c2fc2` |
| `tasks/T4/dbos_arm.py` | `7a14d4df50a2980cf25bde09f66979eafd374f133132ff78a7da2826e98bcd1b` |
| `tasks/T5/fixture.json` | `83d8991720d8eb3cdd61ff73172eefefc88b4eb0791a37e480dda5f8fb3ffe50` |
| `tasks/T5/brief.md` | `00996ef6d50ed3885ea1db6ed3f526bc3e49acc5c72c754aa737d8ce60311491` |
| `tasks/T5/caps.json` | `cda0183659bb803d201d3991f5d665e7c8efcc0dd195245563782a95aa2c2872` |
| `tasks/T5/primordial.prm` | `89dad6b770bc692fa4916e7d9f5afcefc1db6dd20043587aca1c34268e94ebaf` |
| `tasks/T5/plain.py` | `5795bd869dbeebe60c17bdfb134a1d33cf0d7e4bbdf0bb0ad8d4e234f629300a` |
| `tasks/T5/dbos_arm.py` | `03ffd42835e3ca55519a1393fd6f35ee143fd229a14cd61c34f67939e6a48a81` |
| `shim.py` | `f858b8d2e65a929b5853f4e07e2358ff4705ece006906693b117a012c76a3b3d` |
| `supervise.py` | `0fb7379e3b7b4f05e7eeccddfabfb5fb83ee36f286b8c903d5ebd92cb2401249` |
| `measure.py` | `4f00be2599a3a87b2549a5629d1d20ba49513d402ed201a679bd9ac24763ed64` |
| `endstate.py` | `b833fd5e59e14de5a657e73b779a61bdbbec331e7619f0a3bf855948e78ec568` |
| `tasks.py` | `9b9c925e3fa69e6f3575d64d7f87f59ca310fe5430dea365e3aaf63249feee28` |
| `run_eval.py` | `3d7db8af59bf84cb31e875c22c928f6ec5b2cde6b178609accd32508f445312f` |
| `move_note.py` | `76bc82269964fc83a644c2470af485af70308821b96ae4d4f0c1a5d9d7fe5128` |

## Appended after run-001 (amendment 3, 2026-11-04)

The implementations (`tasks/T*/`) are unchanged. Harness files changed after the live run and their
hashes are recorded here; the frozen table above stands.

| File | sha256 |
|---|---|
| `tasks.py` | `676cfe71e2eccee906fb9b3d1de18c572faa6b9d7f2a5356c528ae6b880c5da1` |
| `shim.py` | `98b574e46b713a324d421d83cbab96644b9c75e84d21fc30897421859bd5796b` |
| `measure.py` | `9021fbe72ecd3e2b0f6fd48353279644353a4f88ae8837b9b4073cca864c7804` |
| `aggregate.py` | `8e6a5bf88918b739fb2c0b242ae6368f43f31b4f3beb3be4fe0e7d08dc15c796` |

## Appended for arm T (amendment 4, 2026-11-04 evening)

| File | sha256 |
|---|---|
| `tasks/T1/primordial_typed.prm` | `6a15f64178c60672c9db409b6ba8be36daece421d26843fbc0f9a6d374256b23` |
| `tasks/T3/primordial_typed.prm` | `229ce58c422ad1d161fc0b11d44546542a94af002fb006a50bcc11387a7a8b6d` |
| `tasks/T5/primordial_typed.prm` | `22153406b0037d3849920f6e1a427c056e69a96d061e8bf434554672616b56f2` |
| `run_eval.py` | `9aefaba98e35a5b2dc9ef732c78ab26cf196d731420755f4af0f5a6ad3067db9` |
| `endstate.py` | `9ef620ddd08dddfc85711d8c87d9df54bc0dd7e1111e0a260ee5ac31197ae861` |
| `aggregate.py` | `2ecda72bad537af3089fd505dc36eb56a0df97c02140fc3a1178937e4086d419` |

## Appended after the native typed-call port (amendment 5)

| File | sha256 |
|---|---|
| `shim.py` | `f9174e3f040902c4796119711479f50fb3a6609768e6f0c9d64d1aea54155fb0` |

## Appended for T6 (amendment 7)

| File | sha256 |
|---|---|
| `tasks/T6/fixture.json` | `d0453ca518bc1aecd1003e27c16500f91ac13d2c00c90aec3d6c86e089351b20` |
| `tasks/T6/brief.md` | `42806367e119e661342d7fb89dd12ba8e6acd2fda6959435efc97d76f8a16686` |
| `tasks/T6/caps.json` | `ca40cadf4cccf966284004d2bb0fbe35009197de2ae6af2198133b3c90e702cd` |
| `tasks/T6/primordial.prm` | `7874caf85708a46603c0c640e4174e49ae691fcdc422f3b1a5efa16ad7f32cc0` |
| `tasks/T6/plain.py` | `d7e5b6d74a7caecf0b8f3ecb7fdffc40efbf1fb141e9627d990c9c0e7fdba13b` |
| `tasks/T6/dbos_arm.py` | `82a6d5bb6a272601e32e374a902e27b6bd35b5655b43d6316c44c5b481f25a52` |
| `tasks.py` | `115331badf842bfa70dcc440a0d061687b5b8eb0ad2d238a102a91614979e94e` |
| `measure.py` | `369d5e16f7569098a1c27e5e29e7951c487498fa645fd28f1c6a43aca9d7de63` |

## Appended for arm W (amendment 8, 2026-11-05 early)

No frozen file changed. Added: arm `W` in `run_eval.py` (P's argv plus `--detached-calls`), `endstate.py`, `aggregate.py`; the
shim's kill target and `program_pid` row field; `measure.py`'s attribution by `program_pid`. P's behaviour under the harness is
unchanged (its shim rows carry `program_pid: null`, so the old attribution applies).


## Appended for harness-agnostic generic_cli provider (amendment 12, 2026-12-25)

`tasks/T*/` and `shim.py` are unchanged. `run_eval.py` routes Primordial arms (`P`, `T`, `W`) through `--provider generic_cli --provider-executable <shim>` after removal of the built-in `claude` provider.

| File | sha256 |
|---|---|
| `run_eval.py` | `d483d52a14ffbd07ad1cb5ed24ad49f1b8fabb5b9400ee140dcfec3782885e63` |
