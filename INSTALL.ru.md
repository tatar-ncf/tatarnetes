# Установка Tatarnetes

Tatarnetes — это Kubernetes на татарском языке. `ayda` — обёртка над `kubectl`, которая принимает команды на татарском и английском и отвечает на татарском. Заморозка изменений — это admission webhook, который не даёт менять выбранные пространства имён в татарские праздники и объясняет это на татарском и английском. Ещё один компонент, плагин, переводит веб-интерфейс Headlamp. На этой странице описана установка всех трёх, в кластере и на своём компьютере. Знать татарский для этого не нужно.

## Что можно установить

| Приложение | Что оно делает | Cozystack | Любой Kubernetes | Свой компьютер |
| --- | --- | --- | --- | --- |
| Tatarnetes | Заморозка изменений, под с `ayda` и Headlamp для одного кластера | да | тремя частями, с помощью Helm | нет, нужен кластер |
| Tatarnetes Handbook | Документация в виде сайта | да | да, с помощью Helm | [на сайте](https://tatar-ncf.github.io/tatarnetes/) |
| Tatarnetes Lab | Пять упражнений с `ayda` и заморозкой в браузере | да | да, с помощью Helm | [на сайте](https://tatar-ncf.github.io/tatarnetes/labs/) |
| Tatarnetes Workbench | Всё перечисленное выше одним заказом | да | нет: ему нужны Flux и каталог Cozystack; установите чарты | нет |
| `ayda` | Обёртка над `kubectl` | в поде `toolbox` | в поде `toolbox` | да, в Linux и macOS |

Чтобы понять, о чём речь, ничего не устанавливая, откройте [упражнения](https://tatar-ncf.github.io/tatarnetes/labs/).

## В Cozystack

[Cozystack](https://cozystack.io) — платформа для построения облаков. Её администратор подключает каталоги приложений, а тенанты заказывают из них.

### Что понадобится

- Cozystack 1.7.1 или новее: более ранние версии не умеют подключать каталог таким способом. Команды на этой странице выполнены на версии 1.8.1.
- Для подключения каталога — kubeconfig администратора платформы. Для заказа — kubeconfig тенанта или роль `super-admin` в нём. Роли `admin` доступны только приложения из состава Cozystack.
- Для приложения Tatarnetes — кластер Kubernetes, который тенант заказал в Cozystack (приложение `Kubernetes`). Документации и упражнениям кластер не нужен.
- Немного ресурсов: в кластере тенанта вебхук запускает два пода, каждый из которых запрашивает 10m процессора и 32 МиБ памяти, и ещё один под занимает toolbox. В самом тенанте Headlamp запрашивает 10m и 64 МиБ, а каждый из сайтов — меньше. Тома не нужны.

### Как получить cozypkg и flux

Понадобятся `cozypkg`, менеджер пакетов Cozystack, и программа `flux`, с помощью которой `cozypkg` скачивает каталог. Берите `cozypkg` из последнего релиза Cozystack, даже если сама платформа старше. Команды ниже кладут обе программы в `~/.local/bin`.

Linux (для процессора ARM укажите `ARCH=arm64`):

```bash
ARCH=amd64
mkdir -p ~/.local/bin && cd "$(mktemp -d)"
curl -fsSLO https://github.com/cozystack/cozystack/releases/download/v1.8.1/cozypkg-linux-$ARCH.tar.gz
curl -fsSLO https://github.com/cozystack/cozystack/releases/download/v1.8.1/cozypkg-checksums.txt
sha256sum --check --ignore-missing cozypkg-checksums.txt
tar -xzf cozypkg-linux-$ARCH.tar.gz -C ~/.local/bin cozypkg
curl -fsSLO https://github.com/fluxcd/flux2/releases/download/v2.10.2/flux_2.10.2_linux_$ARCH.tar.gz
curl -fsSLO https://github.com/fluxcd/flux2/releases/download/v2.10.2/flux_2.10.2_checksums.txt
sha256sum --check --ignore-missing flux_2.10.2_checksums.txt
tar -xzf flux_2.10.2_linux_$ARCH.tar.gz -C ~/.local/bin flux
cd - && export PATH="$HOME/.local/bin:$PATH"
```

macOS (для компьютера Mac с процессором Intel укажите `ARCH=amd64`):

```bash
ARCH=arm64
mkdir -p ~/.local/bin && cd "$(mktemp -d)"
curl -fsSLO https://github.com/cozystack/cozystack/releases/download/v1.8.1/cozypkg-darwin-$ARCH.tar.gz
curl -fsSLO https://github.com/cozystack/cozystack/releases/download/v1.8.1/cozypkg-checksums.txt
shasum -a 256 --check --ignore-missing cozypkg-checksums.txt
tar -xzf cozypkg-darwin-$ARCH.tar.gz -C ~/.local/bin cozypkg
curl -fsSLO https://github.com/fluxcd/flux2/releases/download/v2.10.2/flux_2.10.2_darwin_$ARCH.tar.gz
curl -fsSLO https://github.com/fluxcd/flux2/releases/download/v2.10.2/flux_2.10.2_checksums.txt
shasum -a 256 --check --ignore-missing flux_2.10.2_checksums.txt
tar -xzf flux_2.10.2_darwin_$ARCH.tar.gz -C ~/.local/bin flux
cd - && export PATH="$HOME/.local/bin:$PATH"
```

Каждая проверка должна вывести `OK`. После этого `cozypkg --version` выводит `cozypkg version v1.8.1`, а `flux --version` — `flux version 2.10.2`.

### Администратору: подключить каталог

Это делают один раз для всей платформы, с kubeconfig её администратора:

```bash
cozypkg tap oci://ghcr.io/tatar-ncf/tatarnetes/catalog:v1.38.0-tatar.2
```

```text
Tapped oci://ghcr.io/tatar-ncf/tatarnetes/catalog:v1.38.0-tatar.2
  OCIRepository/tap-tatarnetes-catalog
  PackageSource/tatarnetes.apps
Tapping installs nothing. Install an app with:
  cozypkg add tatarnetes.apps
A privileged install component is not installed until you confirm it with 'cozypkg add --allow-privileged'.
```

Теперь платформа знает о каталоге, но тенанты его ещё не видят. Приложения становятся доступны им, когда создан объект `Package`:

```bash
kubectl apply -f - <<EOF
apiVersion: cozystack.io/v1alpha1
kind: Package
metadata:
  name: tatarnetes.apps
spec:
  variant: default
EOF
kubectl wait package/tatarnetes.apps --for=condition=Ready --timeout=5m
```

После этого API-сервер Cozystack перезапускается, чтобы узнать о новых видах объектов. Это занимает до трёх минут. Дождитесь, пока новые виды появятся в списке и перезапуск закончится:

```bash
until kubectl api-resources --api-group=apps.cozystack.io 2>/dev/null | grep tatarnetes; do sleep 5; done
kubectl -n cozy-system rollout status deployment/cozystack-api
```

```text
tatarnetesclusters          apps.cozystack.io/v1alpha1   true   Tatarnetes
tatarneteshandbooks         apps.cozystack.io/v1alpha1   true   TatarnetesHandbook
tatarneteslabs              apps.cozystack.io/v1alpha1   true   TatarnetesLab
tatarnetesworkbenches       apps.cozystack.io/v1alpha1   true   TatarnetesWorkbench
```

**Не нажимайте Enter в ответ на все вопросы `cozypkg add`.** В выводе команды `tap` предлагается выполнить `cozypkg add tatarnetes.apps`: эта команда создаёт такой же `Package`. Но в версии 1.8.1 она сначала спрашивает, какой вариант выбрать для каждого пакета платформы, который упомянут где-либо в зависимостях и не установлен, даже если каталогу он не нужен:

```text
PackageSource: cozystack.keycloak
Available variants:
  1. default
Select variant [1]:
```

Enter здесь означает согласие. На платформе без OIDC так установятся Keycloak, его оператор и пакет `cozystack.cozyplane-cilium-crds`, который относится к другому сетевому плагину. Если вы увидели такой вопрос, нажмите Ctrl-C: пока вы не ответили на последний вопрос, ничего не создаётся. Затем воспользуйтесь манифестом.

Команда `tap` не проверяет подписи. Каталог подписан тем процессом GitHub Actions, который его собрал, и до подключения подпись можно проверить программой [cosign](https://docs.sigstore.dev/cosign/system_config/installation/):

```bash
cosign verify ghcr.io/tatar-ncf/tatarnetes/catalog:v1.38.0-tatar.2 \
  --certificate-identity https://github.com/tatar-ncf/tatarnetes/.github/workflows/publish.yml@refs/heads/main \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

### Тенанту: заказать приложения

Откройте в панели управления маркетплейс своего тенанта, выберите Tatarnetes и укажите в поле `cluster` имя одного из своих кластеров Kubernetes. Для документации и упражнений настройки не нужны.

То же самое манифестами, для тенанта `example`, кластер которого называется `apps`. Настройка `today` делает вид, что сегодня Сабантуй, летний татарский праздник, чтобы заморозку можно было увидеть сразу. Для обычной работы раздел `freeze` не нужен:

```bash
kubectl apply -f - <<EOF
apiVersion: apps.cozystack.io/v1alpha1
kind: Tatarnetes
metadata:
  name: demo
  namespace: tenant-example
spec:
  cluster: apps
  freeze:
    today: "2026-06-20"
---
apiVersion: apps.cozystack.io/v1alpha1
kind: TatarnetesHandbook
metadata:
  name: demo
  namespace: tenant-example
spec: {}
---
apiVersion: apps.cozystack.io/v1alpha1
kind: TatarnetesLab
metadata:
  name: demo
  namespace: tenant-example
spec: {}
EOF
```

Заказ готов, когда в столбце `READY` стоит `True`; обычно это занимает не больше минуты:

```bash
kubectl -n tenant-example get tatarnetesclusters,tatarneteshandbooks,tatarneteslabs
```

В одном кластере может быть только один Tatarnetes, потому что его части внутри кластера всегда называются одинаково.

### Подключиться к кластеру

Теперь вебхук и `ayda` работают в кластере `apps`, в пространстве имён `tatarnetes`. Получите kubeconfig этого кластера:

```bash
kubectl -n tenant-example get tenantsecret kubernetes-apps-admin-kubeconfig \
  -o go-template='{{index .data "admin.conf" | base64decode}}' > apps.kubeconfig
```

Затем перейдите к разделу [«Проверить заморозку изменений»](#проверить-заморозку-изменений) и выполните его команды, предварительно задав `export KUBECONFIG=$PWD/apps.kubeconfig`.

### Открыть Headlamp, документацию и упражнения

Они работают в тенанте, а не в кластере `apps`. Дайте каждому собственное имя, которое указывает на ingress вашего тенанта. Какие имена подходят, знает администратор:

```bash
kubectl -n tenant-example patch tatarnetesclusters demo --type merge -p '{"spec":{"host":"tatarnetes.example.org"}}'
kubectl -n tenant-example patch tatarneteslabs demo --type merge -p '{"spec":{"host":"lab.example.org"}}'
```

Сертификаты выпускает cert-manager, после чего страницы открываются по адресам <https://tatarnetes.example.org> и <https://lab.example.org>. Для документации `host` задают так же.

Headlamp попросит токен кластера `apps`. Токен, который выдаёт эта команда, имеет права toolbox: по умолчанию ему разрешено смотреть всё, кроме объектов Secret:

```bash
kubectl --kubeconfig apps.kubeconfig -n tatarnetes create token toolbox
```

Без имени эти страницы может открыть только администратор платформы, потому что ролям тенанта не разрешено перенаправлять порты:

```bash
kubectl -n tenant-example port-forward service/tatarnetes-demo 8080:80
```

Тогда Headlamp доступен по адресу <http://localhost:8080>. Объекты Service сайтов называются `tatarnetes-handbook-demo` и `tatarnetes-lab-demo`.

### Обновить

Возьмите актуальную версию `cozypkg`, выполните `tap` с новым тегом и посмотрите, какую ревизию скачала платформа:

```bash
kubectl -n cozy-system get ocirepository tap-tatarnetes-catalog \
  -o jsonpath='{.spec.ref.tag}{"\n"}{.status.artifact.revision}{"\n"}'
```

```text
v1.38.0-tatar.2
sha256:d92979c9802a6544ecf013db7b56d1cb12b8706250ffa2ea2f72dd70dd9d754b
```

Сразу после `tap` во второй строке может оставаться прежний digest. Повторяйте команду, пока он не изменится; в нашей проверке на это ушло несколько секунд. Заказы тенантов после этого обновляются сами, добавлять каталог заново не нужно.

### Удалить

Сначала тенанты удаляют свои заказы:

```bash
kubectl -n tenant-example delete tatarnetes.apps.cozystack.io demo
kubectl -n tenant-example delete tatarneteshandbook demo
kubectl -n tenant-example delete tatarneteslab demo
```

Затем администратор удаляет пакет и отключает каталог. Команда `cozypkg del` попросит подтверждения:

```bash
cozypkg del tatarnetes.apps
cozypkg untap tatarnetes.apps
```

В кластере тенанта остаётся пустое пространство имён `tatarnetes`; удалите его командой `kubectl delete namespace tatarnetes`. Если удалить пакет, пока заказы существуют, они продолжат работать, но увидеть или удалить их через `apps.cozystack.io` уже никто не сможет.

## В любом Kubernetes

Понадобятся `kubectl`, [Helm](https://helm.sh/docs/intro/install/) 3.8 или новее и права администратора кластера, потому что вебхук регистрируется для всего кластера. Cozystack, Flux и cert-manager не нужны. Команды ниже выполнены на Kubernetes 1.38 в [kind](https://kind.sigs.k8s.io/).

### Установить заморозку изменений и ayda

Настройка `today` делает вид, что сегодня Сабантуй, чтобы заморозку можно было увидеть сразу. Для обычной работы она не нужна:

```bash
helm install tatarnetes-freeze oci://ghcr.io/tatar-ncf/charts/tatarnetes-freeze --version 1.38.0-tatar.2 \
  --namespace tatarnetes --create-namespace --set today=2026-06-20 --wait
helm install tatarnetes-toolbox oci://ghcr.io/tatar-ncf/charts/tatarnetes-toolbox --version 1.38.0-tatar.2 \
  --namespace tatarnetes --wait
```

### Проверить заморозку изменений

Вебхук смотрит только на пространства имён, на которых стоит его метка:

```bash
kubectl create namespace shop
kubectl -n shop create deployment web --image=nginx:1.29-alpine
kubectl label namespace shop tatar-ncf.github.io/change-freeze=enforce
kubectl -n shop scale deployment web --replicas=2
```

```text
Error from server (Forbidden): admission webhook "enforce.change-freeze.tatar-ncf.github.io" denied the request: … / Today is Sabantuy: changes in namespace "shop" are frozen. For an emergency, annotate the object with "tatar-ncf.github.io/break-glass" and the reason.
```

В экстренном случае запишите причину, и изменение будет принято с предупреждением, в котором она повторяется:

```bash
kubectl -n shop annotate deployment web tatar-ncf.github.io/break-glass='INC-42: payments down'
kubectl -n shop scale deployment web --replicas=2
```

`ayda` в поде toolbox понимает татарский и показывает то же, что kubectl. Эта команда — `kubectl get deployments`:

```bash
kubectl -n tatarnetes exec deploy/toolbox -- ayda күрсәт урнаштыру -n shop
```

```text
NAME   READY   UP-TO-DATE   AVAILABLE   AGE
web    2/2     2            2           40s
```

Поду toolbox разрешено только смотреть. Если при установке задать `--set role=edit` или `--set role=admin`, прав у него будет больше, причём во всех пространствах имён. Когда закончите, удалите пример командой `kubectl delete namespace shop`.

### Установить Headlamp

У [Headlamp](https://headlamp.dev) есть собственный чарт. С этими настройками он берёт наш образ с татарским плагином и не получает прав администратора, которые чарт выдал бы ему по умолчанию, поэтому каждому посетителю нужно войти:

```bash
helm install headlamp headlamp --repo https://kubernetes-sigs.github.io/headlamp/ --version 0.47.0 \
  --namespace tatarnetes --create-namespace --wait \
  --set image.registry=ghcr.io,image.repository=tatar-ncf/tatarnetes-headlamp,image.tag=v1.38.0-tatar.2 \
  --set clusterRoleBinding.create=false
kubectl -n tatarnetes create token toolbox
kubectl -n tatarnetes port-forward service/headlamp 8080:80
```

Откройте <http://localhost:8080> и войдите с токеном, который вывела вторая команда. У этого токена права toolbox, поэтому сначала установите toolbox.

### Установить документацию и упражнения

```bash
helm install handbook oci://ghcr.io/tatar-ncf/charts/tatarnetes-handbook --version 1.38.0-tatar.2 \
  --namespace tatarnetes --create-namespace --wait
helm install lab oci://ghcr.io/tatar-ncf/charts/tatarnetes-lab --version 1.38.0-tatar.2 \
  --namespace tatarnetes --wait
kubectl -n tatarnetes port-forward service/lab 8080:80
```

Откройте <http://localhost:8080>. Документация доступна через `service/handbook`. Параметр `host` публикует сайт под вашим именем, только по HTTPS; для этого нужны ingress-контроллер и cert-manager.

### Удалить

```bash
helm uninstall lab handbook headlamp tatarnetes-toolbox tatarnetes-freeze --namespace tatarnetes
kubectl delete namespace tatarnetes
```

Метки на ваших пространствах имён остаются и без вебхука ни на что не влияют.

## На своём компьютере

`ayda` — это набор shell-скриптов для Linux и macOS. Ей нужен `bash`, и она запускает тот `kubectl`, который у вас установлен, поэтому сначала установите [kubectl](https://kubernetes.io/docs/tasks/tools/).

### С помощью krew

Если вы пользуетесь [krew](https://krew.sigs.k8s.io/), менеджером плагинов для kubectl, он сам проверит контрольную сумму:

```bash
kubectl krew install --manifest-url=https://github.com/tatar-ncf/tatarnetes/releases/download/v1.38.0-tatar.2/ayda.yaml
kubectl ayda ярдәм
```

`ярдәм` — это справка. `ayda` говорит по-татарски, а после `export AYDA_LANG=en` — по-английски. Удалить её можно командой `kubectl krew uninstall ayda`.

### Без krew

```bash
cd "$(mktemp -d)"
curl -fsSLO https://github.com/tatar-ncf/tatarnetes/releases/download/v1.38.0-tatar.2/tatarnetes-v1.38.0-tatar.2.tar.gz
curl -fsSLO https://github.com/tatar-ncf/tatarnetes/releases/download/v1.38.0-tatar.2/ayda.yaml
grep sha256: ayda.yaml
sha256sum tatarnetes-v1.38.0-tatar.2.tar.gz   # on macOS: shasum -a 256
```

Контрольная сумма записана в манифесте для krew. Если две последние команды вывели одно и то же значение, распакуйте архив и создайте ссылку на `ayda` в `~/.local/bin`:

```bash
mkdir -p ~/.local/share/tatarnetes
tar -xzf tatarnetes-v1.38.0-tatar.2.tar.gz -C ~/.local/share/tatarnetes
bash ~/.local/share/tatarnetes/install.sh
cd - && export PATH="$HOME/.local/bin:$PATH"
ayda ярдәм
```

Чтобы удалить её, удалите `~/.local/bin/ayda` и `~/.local/share/tatarnetes`.

## Если что-то не работает

**`cozypkg tap` завершается с ошибкой `exec: "flux": executable file not found in $PATH`.** `cozypkg` скачивает каталоги с помощью программы `flux`. Установите её, как описано в разделе [«Как получить cozypkg и flux»](#как-получить-cozypkg-и-flux).

**`cozypkg add` спрашивает о Keycloak или другом пакете, который вы не заказывали.** Нажмите Ctrl-C и создайте `Package` из манифеста, приведённого выше. Если вы уже ответили на вопросы, посмотрите, что создано, командой `kubectl get packages` и удалите то, чего на платформе раньше не было, например:

```bash
kubectl delete packages.cozystack.io cozystack.keycloak-operator cozystack.keycloak
```

Не используйте для этого `cozypkg del`. Вместе с Keycloak эта команда удаляет все пакеты, у которых он указан в зависимостях, а среди них `cozystack.cozystack-engine` — ядро платформы.

**Каталог подключён, но приложения не появляются.** Посмотрите на загрузку, каталог и пакет в таком порядке:

```bash
kubectl -n cozy-system get ocirepository tap-tatarnetes-catalog
kubectl get packagesource tatarnetes.apps
kubectl get package tatarnetes.apps
```

У первого, у которого в столбце `READY` стоит не `True`, причина написана в столбце `STATUS`. Если пакета нет, значит, выполнена только команда `tap`: создайте `Package`.

**`kubectl apply` отвечает `no matches for kind` или `the backend attempted to redirect this request`.** API-сервер Cozystack перезапускается; это происходит каждый раз, когда приложения добавляют или убирают. Повторите команду через несколько минут.

**Заказ отклонён с ошибкой `Forbidden`.** Вашей роли в тенанте недостаточно. Роли `admin` доступны только приложения из состава Cozystack; попросите роль `super-admin` или используйте kubeconfig тенанта.

**Заказ не переходит в состояние готовности.** Причина написана в его условиях:

```bash
kubectl -n tenant-example get tatarnetesclusters demo -o jsonpath='{range .status.conditions[*]}{.type}={.status}: {.message}{"\n"}{end}'
```

**Заказ готов, но в кластере ничего не появляется.** Проверьте имя в поле `cluster`: заказ с неверным именем не завершается ошибкой. Причину администратор увидит в списке релизов:

```bash
kubectl -n tenant-example get helmreleases
```

```text
could not get KubeConfig secret 'tenant-example/kubernetes-apps-admin-kubeconfig'
```

**Заморозка пропускает любые изменения.** Она действует только в праздник или в день, заданный в `today`, и только в пространствах имён с её меткой. Проверьте метку и поды вебхука:

```bash
kubectl get namespace shop --show-labels
kubectl -n tatarnetes get pods
```

Если вебхук недоступен, изменения тоже принимаются.

**Изменение отклонено, а оно срочное.** Запишите причину в аннотацию объекта, как показано в разделе [«Проверить заморозку изменений»](#проверить-заморозку-изменений), или выключите заморозку для всего пространства имён командой `kubectl label namespace shop tatar-ncf.github.io/change-freeze-`.

**`ayda` или Headlamp отвечает `Forbidden`.** По умолчанию поду toolbox разрешено только смотреть. Задайте ему другую роль в `role` или используйте токен аккаунта, у которого есть нужные права.

**`ayda` отказывается работать и говорит о чае.** Несколько раз в день она делает перерыв на чай. Если поставить перед командой `AYDA_NO_TEA=1`, перерыва не будет.

**Helm или под не может скачать образ с ghcr.io.** Всё, что здесь используется, открыто и не требует входа. Но если на вашем компьютере сохранился просроченный вход, реестр ответит отказом. Удалите его командами `helm registry logout ghcr.io` и `docker logout ghcr.io`.

**`kubectl port-forward` сообщает, что адрес уже используется.** Порт 8080 на вашем компьютере занят другой программой. Возьмите другой, например `18080:80`, и откройте <http://localhost:18080>.
