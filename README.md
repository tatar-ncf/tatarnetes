<div align="center">

<img src="brand/tatarnetes-logo.png" width="160" alt="Tatarnetes logo" />

# Татарнетес / Tatarnetes

**Милли контейнер оркестраторы · A national container orchestrator**

*kubectl һәм Kubernetes өстендәге татарча кабык — түбәтәйле, чәкчәкле, Тукайлы.*
*A Tatar-flavoured shell over kubectl & Kubernetes — with skullcaps, chäkchäk, and Tukay.*

[![License: Tatarch 2.0](https://img.shields.io/badge/License-Tatarch%202.0-1f8a4c)](LICENSE)
[![Made for](https://img.shields.io/badge/%D0%91%D3%A9%D0%B5%D0%BA%20%D1%82%D0%B0%D1%82%D0%B0%D1%80%20%D1%85%D0%B0%D0%BB%D0%BA%D1%8B%D0%BD%D0%B0-d21f2a)](LICENSE)
[![Tea breaks](https://img.shields.io/badge/%F0%9F%8D%B5%20tea%20breaks-3%2Fday-e3a81a)](lib/teatime.sh)

[Татарча](#татарча) · [English](#english) · [Урнаштыру / Install](INSTALL.md) · [Сүзлек / Dictionary](docs/commands.md)

<img src="docs/media/console-tour.gif" width="640" alt="Tatarnetes console tour" />

</div>

> Күренешләр / Screenshots: [уңыш](docs/media/console-success.png) ·
> [чәй тәнәфесе](docs/media/console-tea.png) · [яңа имля](docs/media/console-arab.png) ·
> [хата](docs/media/console-error.png)

---

## Татарча

**Татарнетес** — Kubernetes'ның милли варианты. Ул синең гадәти `kubectl`
өстеннән эшли, ләкин барлык әмерләрне татарча кабул итә, статус-хәбәрләрне
татарчага тәрҗемә итә, һәм һәр адымда сине түбәтәйле йөз, чәкчәк-кыстыбый
һәм Габдулла Тукай юллары белән каршы ала.

> «И туган тел, и матур тел, әткәм-әнкәмнең теле!» — Г. Тукай

### Ни өчен?

- **Татарча әмерләр** — `ayda күрсәт кузаклар` дип язасың, ул `kubectl get pods`
  дип башкара. Гадәти `kubectl` әмерләре дә эшли.
- **Милли асыл атамалары** — под = **кузак**, node = **төен**, service = **хезмәт**,
  namespace = **мәйдан**, ingress = **капка**, secret = **сер**, volume = **күләм**.
- **Җанлы чыгарылыш** — уңышта шат түбәтәйле йөз Татарстанны мактый; хатада —
  ачулы йөз һәм йомшак татар шелтәсе. Арада — Тукай шигырьләре һәм ризыклар.
- **Чәй тәнәфесе** — көненә берничә тапкыр кластер сөтле чәйгә һәм кыстыбыйга
  туктый. Ул вакытта кермә — безгә дә чәй эчәргә кирәк! 🍵
- **Идарә панеле (UI)** — татар келәме фонында, милли төсләрдә.

### Урнаштыру

```bash
git clone https://github.com/tatar-ncf/tatarnetes.git
cd tatarnetes
./install.sh        # ~/.local/bin/ayda символик сылтамасын ясый
# яки кулдан:
export PATH="$PWD/bin:$PATH"
```

Кирәк: `bash` һәм эшләп торган `kubectl` (Татарнетес аны эчтән чакыра).

### Куллану

```bash
ayda күрсәт кузаклар            # kubectl get pods
ayda күрсәт кузаклар -A         # kubectl get pods -A
ayda сөйлә төен tatar-node-1    # kubectl describe node tatar-node-1
ayda көндәлек my-pod            # kubectl logs my-pod
ayda бетер хезмәт my-svc        # kubectl delete svc my-svc
ayda күрсәт барысы -A           # kubectl get all -A

ayda ярдәм                      # ярдәм
ayda сүзлек                     # тулы сүзлек
ayda тукай                      # Тукайдан бер шигырь
ayda чәй                        # чәй тәнәфесе графигы
ayda сабантуй web api           # урнаштырулар чабышы: кем тизрәк Ready
ayda ел                         # кластерның ел йомгаклары
```

Гадәти `kubectl` синтаксисы да кабул ителә: `ayda get pods`.

### Аңлат — татарча `kubectl explain`

`ayda аңлат кузак` башта [милли терминологиядән](docs/terminology.tt.md)
татарча аңлатма бирә (мәгънәсе, төре, kubectl асылы), аннары чын
`kubectl explain pods` кыр схемасын күрсәтә. `кузак.spec.containers` кебек
юллар, `-R`, `--max-depth` эшли; `--кыскача` — глоссарий гына, кластерсыз.
Төшенчәләр исемлеге — `ayda аңлат`.

```bash
ayda аңлат кузак.spec             # глоссарий + kubectl explain pods.spec
ayda аңлат бүлүче                 # scheduler — гомуми төшенчә, схемасыз
```

> **v3.0.0:** элек `аңлат` = `describe` иде; хәзер тасвирлау өчен `сөйлә`.

### Сабантуй — урнаштырулар чабышы

<img src="docs/media/sabantuy.gif" width="720" alt="ayda сабантуй: a race of three deployments" />

`ayda сабантуй web api search` бу урнаштыруларны бер үк вакытта яңадан җибәрә
(`kubectl rollout restart`) һәм кемнең яңа кузаклары тизрәк `Ready` булганын
күрсәтә: терминалда атлар чаба, җиңүчегә тәкә бирелә. Таблица һәркемнең
вакыты кайда үткәнен дә әйтә: чират (кузак төзелгәнче), бүлү (төен
табылганчы), җибәрү (образ төшеп, савыт эшли башлаганчы), әзерлек (`Ready`
булганчы). Вакытлар — API-сервер билгеләреннән, төгәллеге бер секунд.

```bash
ayda сабантуй web api -n shop             # раслау сорый, аннары яңадан җибәрә
ayda сабантуй -l team=checkout --әйе      # селектор буенча; скрипт өчен раслаусыз
ayda сабантуй web api --соңгы             # яңадан җибәрми: соңгы җәюне үлчи
```

- Урнаштыруларны бары исемнәре яки селектор белән алып була; башта исемлек
  күрсәтелә һәм раслау сорала. Терминал булмаса, `--әйе` (`--yes`) мәҗбүри.
- `--соңгы` (`--last`) ReplicaSet'лардан, `Progressing` шартыннан һәм
  вакыйгалардан укый, кластерда бернәрсә дә үзгәртми.
- `--timeout=5m` узгач, финишка җитмәгәннәр таблицада сәбәбе белән кала
  (мәсәлән, `ImagePullBackOff`), чыгу коды — `1`.

### Ел — кластерның ел йомгаклары

<img src="docs/media/year.png" width="720" alt="ayda ел: the year in review" />

`ayda ел` (яки `ayda ел 2026`) бары укый: иң өлкән төен, мәйдан һәм кузак,
яңадан кабызылу рекордсмены, иң тынгысыз урнаштыру, елда төзелгән объектлар
(төрләре һәм айлары буенча), иң еш образлар. Бетерелгән объектларны API
хәтерләми, шуңа алар санга керми, һәм бу хисапта әйтелә. Серләр һәм
көйләмәләр сорап алынмый. Рөхсәт җитмәсә, `ayda` үз мәйданың белән чикләнә
һәм нәрсәне күрә алмаганын яза; `-n <мәйдан>` — бер мәйдан гына.

### Tab-тулыландыру (bash, zsh)

`ayda күр<Tab>` → `күрсәт`, аннары асыл төрләре (`кузаклар`, `төеннәр`…),
аннары кластердагы исемнәр. Сүзләр сайланган язуда тәкъдим ителә
(`AYDA_ALIF=latin`: `kür<Tab>` → `kürsät`; `arab` — Яңа имля). Исемнәр бер генә
укучы әмер белән алына — `kubectl get <асыл> -o name --request-timeout=2s`
(`AYDA_COMPLETE_TIMEOUT`); чәй вакытында кластерга мөрәҗәгать юк.

```bash
# bash — ~/.bashrc
source /path/to/tatarnetes/completion/ayda.bash
# zsh — ~/.zshrc (compinit'тан соң)
source /path/to/tatarnetes/completion/_ayda
#   яки compinit'ка кадәр: fpath=(/path/to/tatarnetes/completion $fpath)
# kubectl ayda <Tab> (krew): kubectl_complete-ayda PATH'та булсын
ln -s "$(dirname "$(readlink ~/.krew/bin/kubectl-ayda)")/kubectl_complete-ayda" ~/.krew/bin/
```

### Милли-нативлык (тирән мөмкинлекләр)

- **Тел сайлау** — `AYDA_LANG=tt|en`. Интерфейс юллары [`locale/*.po`](locale/) да
  (gettext) — носителеләр PR аша тәрҗемә итә ала, кодка тимичә.
- **Өч язу** — `AYDA_ALIF=cyrl|latin|arab`: кирилл, **Яңалиф** (латин), **Яңа имля**
  (татар гарәп язуы, 1920нче еллар — фонематик, сүз башы сузыгына hamza ташучысы,
  RTL+тоташу терминалда). `ayda kürsät kuzaklar` — латинча керем дә эшли;
  гарәпчә (Яңа имля) язылган әмерләр дә таныла.
- **Милли терминология** — [docs/terminology.tt.md](docs/terminology.tt.md):
  Kubernetes төшенчәләренә татарча IT-сүзлек (реаль өлеш, пародия түгел).
- **Классик поэзия** — Тукай, Җәлил, Дәрдмәнд, Сибгат Хәким + халык мәкальләре;
  барысы да чыганак буенча тикшерелгән ([data/](data/), [VERIFICATION](data/VERIFICATION.tt.md)).
  `ayda шигырь`, `ayda мәкаль`.
- **Хата тәрҗемәсе** — kubectl хатасы (NotFound, Forbidden, timeout…) татарча киңәш белән.
- **Хуҗалыкчыллык** — артык реплика (`--replicas=50`) соралса: «Акчаны әрәм итмә!».
- **Кунакчыллык** — яңа контекстка (төбәк) беренче тапкыр кергәндә каршы ала.
- **Календарь** — җомга, Нәүрүз, Сабантуй, байрам көннәрендә бәйрәм баннеры;
  31 декабрьдән 8 гыйнварга кадәр — Кыш Бабай белән Кар Кызы.
- **krew плагины** — `kubectl ayda ...` (кара [plugins/ayda.yaml](plugins/ayda.yaml)).

### Көйләмәләр (environment)

| Үзгәрешле | Мәгънәсе |
|---|---|
| `AYDA_LANG=tt\|en` | интерфейс теле (default: `tt`) |
| `AYDA_ALIF=cyrl\|latin\|arab` | язу төре (кирилл/яңалиф/яңа имля) |
| `AYDA_KUBECTL=<юл>` | kubectl юлы (default: `kubectl`) |
| `AYDA_BACKEND=kubectl\|skctl` | нигез: kubectl яки Sheeternetes `skctl` (default: `kubectl`) |
| `AYDA_SKCTL=<юл>` | skctl юлы (default: `skctl`) |
| `AYDA_NO_TEA=1` | чәй тәнәфесен узып китү |
| `AYDA_FORCE_TEA=1` | чәй экранын мәҗбүри күрсәтү (демо/тест) |
| `AYDA_FINOPS_MAX=<сан>` | реплика чиге (default 10) |
| `AYDA_COMPLETE_TIMEOUT=2s` | Tab-тулыландыруда кластерны көтү чиге |
| `AYDA_PLAIN=1` | бизәксез, төссез (скрипт өчен) |
| `AYDA_QUIET=1` | бизәкләрне сүндерү |
| `AYDA_FORCE_FUN=1` | торбада (pipe) да бизәк күрсәтү |
| `NO_COLOR=1` | төссез |

> Бизәкләр `stderr`'га чыга, шуңа `ayda күрсәт кузаклар -o json | jq` чиста эшли.

### Sheeternetes нигезе (SNCF × TNCF)

`AYDA_BACKEND=skctl` куйсаң, татарча әмерләр `kubectl` урынына
[Sheeternetes](https://github.com/sncfoundation/sheeternetes)'ның `skctl`'ына
күчә — кластерың электрон таблицада булса да, татарча идарә итәсең.

```bash
export AYDA_BACKEND=skctl WEBAPP_URL=http://localhost:8787 TOKEN=...
ayda күрсәт кузаклар                        # skctl get pods
ayda кулла -f lab/hello-web.json            # skctl apply lab/hello-web.json
ayda күпәйт урнаштыру web --replicas=3      # skctl scale web 3
ayda бетер урнаштыру web                    # skctl delete web
ayda тамгала төен a disk=ssd                # skctl label a disk=ssd
ayda cordon a                               # skctl cordon a
ayda күчер web-1 b                          # skctl migrate web-1 b
```

`skctl` бары `get` (кузак/төен/урнаштыру/вакыйга), `apply -f`, `scale`, `delete`
(урнаштыру гына), `cordon`/`uncordon`/`drain`, `label`/`taint` (төен гына) һәм
`migrate` (`күчер`) белә. Калганы — `сөйлә`, `көндәлек`, `кер`, флаглар (`-A`,
`-o json`…) — татарча хата белән кире кагыла, **бернәрсә дә эшләтелми**, чыгу
коды `69`. `AYDA_SKCTL=<юл>` — skctl юлы.

### Бәйрәмдә үзгәрешләр тыела (change freeze)

`tatarnetes-freeze` — кластерга куела торган admission-вебхук: Ураза гаете,
Корбан бәйрәме һәм Сабан туенда ([data/holidays.tt](data/holidays.tt) — бары
тик расланган, елы белән язылган даталар, Казан вакыты белән) тамгаланган
мәйданнарда үзгәрешләрне кире кага. Ел өчен расланган даталар булмаса, вебхук
тыймый, ә моны һәр үзгәрешкә кисәтү итеп әйтә (`ayda` та әйтә); атна саен
`holidays-watch` issue ача. Хәбәрләр — шул ук `locale/*.po` каталогыннан,
татарча һәм инглизчә.

```bash
helm install freeze charts/tatarnetes-freeze -n tatarnetes-freeze --create-namespace
kubectl label ns shop tatar-ncf.github.io/change-freeze=enforce   # яки =warn
# ашыгыч эш: объектка сәбәп белән искәрмә
kubectl annotate deploy web tatar-ncf.github.io/break-glass="INC-42: түләүләр төште"
```

- `enforce` — кире кага; `warn` — үткәрә, ләкин кисәтә; `--set mode=warn` —
  бөтен кластер өчен сынау режимы.
- Кешенең үлчәм үзгәртүе (`kubectl scale`, `ayda күпәйт`) — урнаштыру,
  StatefulSet, ReplicaSet өчен — шулай ук тыела. Scale соравында искәрмәләр
  юк, шуңа күрә вебхук break-glass искәрмәсен ана объекттан укый (моның өчен
  аңа шул өч төрне `get` итү хокукы бирелә).
- Кластерның үз контроллерлары (`kube-system`, шул исәптән HPA), KEDA
  операторы, төеннәр, `events`, `leases` тыелмый; вебхук эшләмәсә, үзгәрешләр
  уза (`failurePolicy: Ignore`).
- Сертификат — Helm ясый яки cert-manager (`--set certManager.enabled=true`).
- Яңа ел тыюы — аерым көйләмә: `--set newYear.enabled=true` белән вебхук ел
  саен 31 декабрьдән 8 гыйнварга кадәр (ул көн дә керә) тамгаланган
  мәйданнарны туңдыра: Кыш Бабай белән Кар Кызы кунакта. Көйләмәсе булмаса,
  элеккечә эшли. Бу көннәр Ураза, Корбан һәм Сабантуй даталарын раслау булып
  саналмый.
- Бәйрәм булмаган көнне сынап карау өчен `--set today=2026-06-20` — бүген
  Сабан туе дип исәпли; `tests/e2e-freeze.sh` kind кластерында шулай эшли.

### Куллама — чыгарылыш бер савытта

Кулламада ит, салма һәм кишер-суган туравы аерым пешә, аннары бер савытта
шулпа белән кушыла. Татарнетес кисәкләре (`ayda`, тыю вебхугы, UI, TatarOS,
kuberoot нигезе) дә аерым пешә; [`kullama/recipe.yaml`](kullama/recipe.yaml) —
бергә эшли торган версияләр җыелмасы, `kullama` исемле kubepkg мета-пакеты.
Релиз тамгасы шушы савытка куела.

```bash
ayda куллама    # һәр кисәк: савытта, урнашкан, соңгы релиз, хөкем, «артык пешкән»
```

Аш, чыганаклар, бер кисәкне алмаштыру (kubepkg) — [kullama/README.md](kullama/README.md).

### Идарә панеле (UI)

Милли идарә панеле — аерым репозиторийда:
[**tatar-ncf/tatarnetes-ui**](https://github.com/tatar-ncf/tatarnetes-ui).
Татар келәме фонында, милли төсләрдә; чәй тәнәфесендә ул да ябыла.

---

## English

**Tatarnetes** is the national edition of Kubernetes. It runs on top of your
ordinary `kubectl`, but accepts every command in Tatar, translates status
messages into Tatar, and greets you at every step with a skullcap-wearing face,
Tatar dishes, and lines of the classic poet Gabdulla Tukay.

### Why?

- **Tatar commands** — you type `ayda күрсәт кузаклар`, it runs `kubectl get pods`.
  Plain `kubectl` commands work too.
- **National resource names** — pod = **кузак** (pea pod), node = **төен** (knot),
  service = **хезмәт**, namespace = **мәйдан**, ingress = **капка** (gate),
  secret = **сер**, volume = **күләм**.
- **Living output** — on success a happy skullcap face praises Tatarstan; on error
  an angry face and a gentle Tatar scolding. In between: Tukay verses and dishes.
- **Tea breaks** — several times a day the cluster stops for tea-with-milk and
  kystybyj. Don't knock then — let us drink our tea! 🍵
- **Dashboard (UI)** — on a Tatar-carpet background, in national colours.

### Install

[INSTALL.md](INSTALL.md) has everything in one place: `ayda` on your computer, the
change freeze and Headlamp on any Kubernetes, and the applications in Cozystack.
To run `ayda` from a clone:

```bash
git clone https://github.com/tatar-ncf/tatarnetes.git
cd tatarnetes && ./install.sh
# or: export PATH="$PWD/bin:$PATH"
```

Requires `bash` and a working `kubectl` (Tatarnetes calls it under the hood).

### Usage

```bash
ayda күрсәт кузаклар      # kubectl get pods
ayda get pods            # also works (plain kubectl passthrough)
ayda ярдәм               # help
ayda сүзлек              # full dictionary
```

See the full command map in **[docs/commands.md](docs/commands.md)** and the
architecture in **[docs/architecture.md](docs/architecture.md)**.

### `аңлат` — a Tatar `kubectl explain`

`ayda аңлат кузак` first prints the Tatar explanation from the
[glossary](docs/terminology.tt.md) (meaning, kind of term, kubectl resource),
then the field schema from the real `kubectl explain pods`. Paths such as
`кузак.spec.containers`, `-R` and `--max-depth` work; `--кыскача` (or `--brief`)
prints the glossary entry only, without a cluster. `ayda аңлат` lists all terms.

> **v3.0.0:** `аңлат` used to mean `describe`; use `сөйлә` for that now.

### `сабантуй` — a race of deployments

<img src="docs/media/sabantuy.gif" width="720" alt="ayda сабантуй: a race of three deployments" />

`ayda сабантуй web api search` (also `sabantuy`, `race`) restarts these
deployments together with `kubectl rollout restart` and shows whose new pods
are all `Ready` first. Horses run across the terminal, and the winner gets the
ram, the prize of the wrestling at Sabantuy. The table also shows where each one's time went: queue
(until the pod is created), schedule (until it gets a node), start (image
pulled, containers running) and readiness (until `Ready`). The times come from
the API server's timestamps, so they are whole seconds.

```bash
ayda сабантуй web api -n shop          # asks for confirmation, then restarts
ayda сабантуй -l team=checkout --yes   # by selector; no question, for scripts
ayda сабантуй web api --last           # restarts nothing: measures the last rollout
```

- Deployments race only when you name them or give a selector. The list is
  shown and confirmed first; without a terminal, `--yes` is required.
- `--last` reads ReplicaSets, the `Progressing` condition and events, and
  changes nothing in the cluster.
- After `--timeout=5m` those who have not finished stay in the table with the
  reason (`ImagePullBackOff`, for example), and the exit code is `1`.

### `ел` — the cluster's year in review

<img src="docs/media/year.png" width="720" alt="ayda ел: the year in review" />

`ayda ел` (or `ayda year 2026`) only reads: the oldest node, namespace and
running pod, the restart record, the most restless deployment, the objects
created that year by kind and by month, and the most used images. The API does
not remember deleted objects, so they are not counted, and the report says so.
Secrets and configmaps are never requested. Without cluster-wide rights `ayda`
falls back to your namespace and names what it could not see; `-n <namespace>`
limits it to one.

### Tab completion (bash, zsh)

`ayda күр<Tab>` → `күрсәт`, then resource kinds, then resource names from the
cluster. Words are offered in the active script (`AYDA_ALIF=latin`: `kür<Tab>` →
`kürsät`; `arab` gives Yaña imlâ). Names come from a single read-only call,
`kubectl get <kind> -o name --request-timeout=2s` (`AYDA_COMPLETE_TIMEOUT`); during
tea the cluster is not contacted.

```bash
source /path/to/tatarnetes/completion/ayda.bash   # bash, in ~/.bashrc
source /path/to/tatarnetes/completion/_ayda       # zsh, in ~/.zshrc after compinit
# kubectl ayda <Tab> via krew: put kubectl_complete-ayda on PATH
ln -s "$(dirname "$(readlink ~/.krew/bin/kubectl-ayda)")/kubectl_complete-ayda" ~/.krew/bin/
```

### Sheeternetes backend (SNCF × TNCF)

With `AYDA_BACKEND=skctl`, Tatar commands drive the
[Sheeternetes](https://github.com/sncfoundation/sheeternetes) CLI `skctl`
instead of `kubectl` — a spreadsheet cluster, run in Tatar.

```bash
export AYDA_BACKEND=skctl WEBAPP_URL=http://localhost:8787 TOKEN=...
ayda күрсәт кузаклар                        # skctl get pods
ayda күпәйт урнаштыру web --replicas=3      # skctl scale web 3
ayda күчер web-1 b                          # skctl migrate web-1 b
```

Only what `skctl` actually supports is mapped: `get` (pods/nodes/deployments/events),
`apply -f`, `scale` and `delete` (deployments), `cordon`/`uncordon`/`drain`,
`label`/`taint` (nodes) and `migrate` (`күчер`). Anything else — `describe`, `logs`,
`exec`, flags like `-A` or `-o json` — is refused with a translated error, **nothing is
executed**, and the exit code is `69`. Set `AYDA_SKCTL=<path>` if `skctl` is not on `PATH`.

---

### Change freeze on holidays

`tatarnetes-freeze` is a validating admission webhook that denies changes in
opted-in namespaces on Eid al-Fitr (Uraza), Eid al-Adha (Qorban) and Sabantuy:
only the verified, dated entries of [data/holidays.tt](data/holidays.tt) count,
and the day is Kazan's. In a year without verified dates it freezes nothing and
says so in a warning on every change (so does `ayda`), and the weekly
`holidays-watch` workflow opens an issue. Its messages come from the same
`locale/*.po` catalog, in Tatar and English.

```bash
helm install freeze charts/tatarnetes-freeze -n tatarnetes-freeze --create-namespace
kubectl label ns shop tatar-ncf.github.io/change-freeze=enforce   # or =warn
# an emergency: annotate the object with the reason
kubectl annotate deploy web tatar-ncf.github.io/break-glass="INC-42: payments down"
```

- `enforce` denies, `warn` lets the change through with a warning, and
  `--set mode=warn` turns the whole cluster's freeze into a dry run.
- A human `kubectl scale` of a deployment, statefulset or replicaset is
  frozen too. A scale request carries no annotations, so the webhook reads
  break-glass off the parent object; its service account may `get` those
  three kinds and nothing else.
- The cluster's own controllers (`kube-system` service accounts, the HPA
  among them, the controller manager, the scheduler), KEDA's operator
  (`keda:keda-operator`), nodes, `events` and `leases` are never frozen, and
  other subresources such as `status` pass; an unreachable webhook lets
  changes through (`failurePolicy: Ignore`).
- The serving certificate comes from the chart, kept across upgrades, or from
  cert-manager (`--set certManager.enabled=true`). Next year's dates can be
  given with `--set-file holidays=...` before a new image is out.
- The New Year freeze is a setting of its own: with
  `--set newYear.enabled=true` the webhook also freezes the labelled
  namespaces from December 31 through January 8 of every year, while Kysh
  Babay and Kar Kyzy, the Tatar Father Frost and Snow Maiden, are visiting.
  Without it nothing changes. These days never count as verified dates for
  Uraza, Qorban and Sabantuy.
- To try the freeze on a day that is not a holiday, `--set today=2026-06-20`
  pretends the date is Sabantuy; `tests/e2e-freeze.sh` does this on kind.

### Install in Cozystack

[Cozystack](https://cozystack.io) is a platform for building clouds. Its
tenants can order Tatarnetes from the catalog for a Kubernetes cluster of
theirs: the change freeze and a pod with `ayda` go into the cluster, and
Headlamp with the Tatarnetes plugin runs next to it and asks for a token. The
administrator connects the repository once:

```bash
cozypkg tap oci://ghcr.io/tatar-ncf/tatarnetes/catalog:v1.38.0-tatar.2
```

and creates a `Package`, as [INSTALL.md](INSTALL.md#connect-the-catalog-administrator) shows.

The tenant then names the cluster. Here the calendar is set to Sabantuy, and
the namespace `shop` has the freeze label:

```console
$ helm install tatarnetes-demo ./tatarnetes -f platform.yaml --set cluster=tatarnetes --set freeze.today=2026-06-20 --wait
$ kubectl -n shop scale deployment web --replicas=5
Error from server (Forbidden): admission webhook "enforce.change-freeze.tatar-ncf.github.io" denied the request: … / Today is Sabantuy: changes in namespace "shop" are frozen. For an emergency, annotate the object with "tatar-ncf.github.io/break-glass" and the reason.
```

The catalog also has the handbook, five [browser labs](https://tatar-ncf.github.io/tatarnetes/labs/)
and a workbench that installs everything together:
[marketplace/README.md](marketplace/README.md).

### Kullama: the release as one dish

In kullama the meat, the salma and the carrot-and-onion dressing are cooked
separately and then put together in one pan with the broth. Tatarnetes'
components (`ayda`, the change freeze, the UI, TatarOS, the kuberoot base) are
cooked separately too; [`kullama/recipe.yaml`](kullama/recipe.yaml), a kubepkg
meta package named `kullama`, pins the versions that work together, and the
release tag goes on it. `ayda куллама` (`kullama`, `dish`) prints each
ingredient: pinned, installed, latest release, verdict, and whether it is
overcooked (behind its upstream). The dish, its sources and swapping one
ingredient with kubepkg: [kullama/README.md](kullama/README.md).

## Гаилә / Family

| Проект | Ни ул | Repo |
|---|---|---|
| 🐘 **Татарнетес** | Милли Kubernetes (бу репо) | `tatar-ncf/tatarnetes` |
| 🖥 **Татарнетес UI** | Милли идарә панеле | `tatar-ncf/tatarnetes-ui` |
| 🐧 **TatarOS Linux** | Милли Talos — Татарнетес йөртүче ОС | `tatar-ncf/tataros` |

Барысы да [**Tatar-Native Computing Foundation**](https://github.com/tatar-ncf)
кул астында.

## Лицензия / License

[**Tatarch License 2.0**](LICENSE) — Apache 2.0 нигезендә, ләкин эпик тел белән.
Бу җимеш рухи яктан **бөтен бөек татар халкына** нисбәтле.

This Work belongs, in spirit, to the **great Tatar people**.

<div align="center">

**Рәхмәт яугыры! Татарстан алга! Яшә, ирекле код!** 🟢⚪🔴

</div>
