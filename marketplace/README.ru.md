[English](README.md)

# Tatarnetes в Cozystack

Cozystack — платформа для построения облаков. Её тенанты заказывают кластеры Kubernetes из каталога, и этот каталог можно дополнить приложениями Tatarnetes. Тенанту достаточно указать имя своего кластера, чтобы получить для него заморозку изменений на праздники, `ayda` и веб-интерфейс Headlamp с плагином Tatarnetes.

| Приложение | Что получает тенант |
|---|---|
| Tatarnetes | Вебхук заморозки и под с `ayda` внутри указанного кластера, а также Headlamp для этого кластера в неймспейсе тенанта |
| Tatarnetes Handbook | Эту документацию в виде сайта, который работает у тенанта |
| Tatarnetes Lab | Пять упражнений с `ayda` и заморозкой, которые выполняются в браузере |
| Tatarnetes Workbench | Все три приложения сразу, одним заказом |

## Подключить репозиторий

Репозиторий один раз подключает администратор платформы:

```bash
cozypkg tap oci://ghcr.io/tatar-ncf/tatarnetes/catalog:v1.38.0-tatar.2
kubectl apply -f - <<EOF
apiVersion: cozystack.io/v1alpha1
kind: Package
metadata:
  name: tatarnetes.apps
spec:
  variant: default
EOF
```

Для команды `tap` нужна программа `flux`. Заказывать приложения из подключённого каталога может роль `super-admin` тенанта. Как установить обе программы и чего ждать от `cozypkg add`, рассказывает [инструкция по установке](../INSTALL.ru.md).

Три образа и сам каталог подписывает с помощью cosign workflow `publish.yml`. Чьей должна быть подпись, указано в файле `index/tatarnetes.yaml`.

## Установить в кластер

Для работы Tatarnetes нужно приложение `Kubernetes` в том же тенанте. Его имя указывают в параметре `cluster`. Остальные параметры можно не менять, а пароли и kubeconfig в них не передаются: Cozystack хранит kubeconfig администратора каждого кластера в секрете `kubernetes-<name>-admin-kubeconfig`, и Tatarnetes читает его оттуда.

В примере ниже чарт устанавливается через Helm, а в календаре выставлен Сабантуй, чтобы сразу увидеть заморозку в действии:

```console
$ helm install tatarnetes-demo ./tatarnetes -f platform.yaml --set cluster=tatarnetes --set freeze.today=2026-06-20 --wait
$ kubectl wait helmrelease/tatarnetes-demo-freeze helmrelease/tatarnetes-demo-toolbox --for=condition=Ready --timeout=5m
helmrelease.helm.toolkit.fluxcd.io/tatarnetes-demo-freeze condition met
helmrelease.helm.toolkit.fluxcd.io/tatarnetes-demo-toolbox condition met
```

После этого в кластере тенанта появляются поды:

```console
$ kubectl -n tatarnetes get pods
NAME                                 READY   STATUS    RESTARTS   AGE
tatarnetes-freeze-5575864ccc-8djjw   1/1     Running   0          32s
tatarnetes-freeze-5575864ccc-mmc5l   1/1     Running   0          32s
toolbox-867944dc-7n79s               1/1     Running   0          33s
```

## Заморозить неймспейс

Вебхук следит только за теми неймспейсами, на которых стоит его метка. В праздник он отклоняет изменение и объясняет, как провести его в экстренном случае:

```console
$ kubectl label namespace shop tatar-ncf.github.io/change-freeze=enforce
namespace/shop labeled
$ kubectl -n shop scale deployment web --replicas=5
Error from server (Forbidden): admission webhook "enforce.change-freeze.tatar-ncf.github.io" denied the request: Бүген Сабан туе — «shop» мәйданында үзгәрешләр тыела. Ашыгыч булса, объектка «tatar-ncf.github.io/break-glass» искәрмәсен куй (сәбәбе белән). / Today is Sabantuy: changes in namespace "shop" are frozen. For an emergency, annotate the object with "tatar-ncf.github.io/break-glass" and the reason.
```

Если добавить объекту аннотацию с причиной, изменение пройдёт, а причина повторится в предупреждении:

```console
$ kubectl -n shop annotate deployment web tatar-ncf.github.io/break-glass='INC-42: payments down'
Warning: Бүген Сабан туе — тыюны «tatar-ncf.github.io/break-glass» искәрмәсе узып китте: INC-42: payments down / Today is Sabantuy: the "tatar-ncf.github.io/break-glass" annotation let this change through the freeze: INC-42: payments down
deployment.apps/web annotated
$ kubectl -n shop scale deployment web --replicas=5
deployment.apps/web scaled
```

## Работать с ayda

В поде `toolbox` установлены `ayda` и `kubectl`, и работают они от имени отдельного сервисного аккаунта. Его права во всех неймспейсах задаёт параметр `toolbox.role`: это `view`, `edit` или `admin`, то есть стандартные роли самого Kubernetes. По умолчанию стоит `view`, поэтому `ayda` может показать деплоймент, но не может удалить его или прочитать секреты:

```console
$ kubectl -n tatarnetes exec deploy/toolbox -- ayda күрсәт урнаштыру -n shop
NAME   READY   UP-TO-DATE   AVAILABLE   AGE
web    5/5     5            5           28s
$ kubectl -n tatarnetes exec deploy/toolbox -- kubectl delete deployment web -n shop
Error from server (Forbidden): deployments.apps "web" is forbidden: User "system:serviceaccount:tatarnetes:toolbox" cannot delete resource "deployments" in API group "apps" in the namespace "shop"
```

## Открыть Headlamp

Headlamp работает в тенанте и просит у каждого пользователя токен кластера, а без токена показывает только страницу входа. Токен пода `toolbox` даёт те же права, что указаны в `toolbox.role`:

```bash
kubectl -n tatarnetes create token toolbox
```

Если параметр `host` пустой, у Headlamp есть только Service, и открыть его можно командой `kubectl port-forward service/<release> 8080:80` в неймспейсе тенанта. Если указать имя хоста, для Headlamp создаётся Ingress с HTTPS.

Headlamp выполняет действия всех посетителей с теми учётными данными, которые лежат в его kubeconfig, поэтому данные администратора к нему попадать не должны. Init-контейнер берёт из секрета только адрес кластера и сертификат CA и записывает их в kubeconfig без учётных данных. Контейнер Headlamp получает лишь этот файл.

## Как устроена установка

Вебхук должен работать там, где до него может достучаться API-сервер, поэтому вебхук и под `toolbox` устанавливаются в кластер тенанта. Для каждого из них приложение создаёт `HelmRelease`, в котором поле `spec.kubeConfig` указывает на секрет с kubeconfig кластера. Точно так же Cozystack устанавливает дополнения в собственные кластеры Kubernetes. Headlamp и оба сайта прав в кластере не требуют и остаются в тенанте.

Релизы Helm в кластере всегда называются `tatarnetes-freeze` и `tatarnetes-toolbox` и находятся в неймспейсе `tatarnetes`, поэтому в один кластер можно установить только один Tatarnetes. При удалении приложения удаляются оба релиза вместе с конфигурацией вебхука.

## Разработка каталога

Команда `make gen` создаёт описания приложений из файлов `values.schema.json` и логотипов чартов. Команда `make check` рендерит все чарты, запускает `cozypkg validate` и сверяет ссылки с компонентами, а затем намеренно ломает каждую проверяемую часть и убеждается, что проверка это замечает. Для неё нужны `helm`, PyYAML и `cozypkg`.

Скрипт `tools/sandbox-e2e.sh` устанавливает приложения в тенант работающего Cozystack, не подключая репозиторий: чарты раздаёт под, а объекты `ExternalArtifact` в неймспейсе тенанта сообщают о них Flux. Скрипт устанавливает Workbench, удаляет его, ставит три приложения по отдельности и проверяет заморозку, `ayda`, вход в Headlamp и страницы сайтов. Нужные переменные перечислены в начале скрипта.

Чтобы выпустить релиз, отправьте тег, дождитесь, пока `release.yml` опубликует образ вебхука, и запустите `gh workflow run publish.yml --ref main -f tag=<tag>`.
