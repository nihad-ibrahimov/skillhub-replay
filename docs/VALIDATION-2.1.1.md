# SkillHub Replay 2.1.1 evaluation

These checks measure the local simulator. They do not establish what an agent will run or whether it can complete the task.

## Same requests before and after the routing changes

The broader comparison used 14 collections and 383 distinct target names. The results below were unchanged from the development baseline. These are internal English regression tasks, including variations of similar requests. The installed collections and external snapshots can change.

| Check | Result |
| --- | ---: |
| Expected skill ranked first | 1,365 / 1,420 |
| Expected skill among the first three | 1,404 / 1,420 |
| Unrelated requests returning no suggestion | 162 / 162 |

Of the 55 first-choice misses, 39 included the intended skill at position two or three. The other 16 missed it in the first three. The 162 unrelated tasks are counted separately.

## Library and routing

Six catalogs covered local skills, Expo, Cloudflare, Supabase, Stripe and installed plugins. Replay matched the expected skill for all 402 revised examples from 134 distinct skill names, including 60 examples for 20 named templates. Some examples explicitly include a skill or template title. This measures whether the library's own examples work. It is an easier task than matching a new request written by a user.

The [seven original misses](ROUTING.md#the-original-seven-misses) included two platform questions and five template prompts. The platform questions now work unchanged. The five template examples were rewritten. Their original text prompts for clarification when several templates fit.

| Focused suite | First run | After fixes |
| --- | ---: | ---: |
| Main | 44 / 60 | 60 / 60 |
| Transfer | 33 / 40 | 40 / 40 |
| Check | 30 / 32 | 32 / 32 |
| Validation | 23 / 26 | 26 / 26 |

The last set initially missed a storage question, an upstream error and a provider migration. All four suites informed the changes. The final 158 checks include 144 first choices and 14 requests for clarification. [Run these checks](ROUTING.md#repeat-the-checks) against local copies of the catalogs. The model weights were unchanged.
