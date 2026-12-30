[Русская версия](README.ru.md)

# Tatarnetes in Cozystack

Cozystack is a platform for building clouds, and its tenants order Kubernetes clusters from a catalog. This directory adds Tatarnetes to that catalog: a tenant names one of its clusters and gets the holiday change freeze, `ayda` and Headlamp with the Tatarnetes plugin for it.

| Application | What the tenant gets |
|---|---|
| Tatarnetes | The change-freeze webhook and a pod with `ayda` inside the named cluster, and Headlamp for that cluster in the tenant's namespace |
| Tatarnetes Handbook | This documentation as a site in the tenant |
| Tatarnetes Lab | Five exercises with `ayda` and the freeze that run in the browser |
| Tatarnetes Workbench | The three above, ordered as one application |

## Connect the repository

The administrator of the platform connects the repository once:

```bash
cozypkg tap oci://ghcr.io/tatar-ncf/tatarnetes/catalog:v1.38.0-tatar.2
```

Then a `Package` offers the applications to the tenants. [INSTALL.md](../INSTALL.md#connect-the-catalog-administrator) has its manifest, what `cozypkg` needs, how to update and remove the catalog, and why `cozypkg add` is not the way to create the package. It also covers clusters without Cozystack.

The three images and the catalog itself are signed with cosign by the workflow `publish.yml`. `index/tatarnetes.yaml` names the identity to expect in the signature.

## Install into a cluster

Tatarnetes needs a `Kubernetes` application in the same tenant. Give its name in `cluster`; there is nothing else to fill in, and no password or kubeconfig goes into the values. Cozystack keeps the administrator's kubeconfig of each cluster in the Secret `kubernetes-<name>-admin-kubeconfig`, and Tatarnetes reads it from there.

This installs the chart with Helm, with the calendar set to Sabantuy so that the freeze can be seen at once:

```console
$ helm install tatarnetes-demo ./tatarnetes -f platform.yaml --set cluster=tatarnetes --set freeze.today=2026-06-20 --wait
$ kubectl wait helmrelease/tatarnetes-demo-freeze helmrelease/tatarnetes-demo-toolbox --for=condition=Ready --timeout=5m
helmrelease.helm.toolkit.fluxcd.io/tatarnetes-demo-freeze condition met
helmrelease.helm.toolkit.fluxcd.io/tatarnetes-demo-toolbox condition met
```

The rest happens in the tenant's cluster:

```console
$ kubectl -n tatarnetes get pods
NAME                                 READY   STATUS    RESTARTS   AGE
tatarnetes-freeze-5575864ccc-8djjw   1/1     Running   0          32s
tatarnetes-freeze-5575864ccc-mmc5l   1/1     Running   0          32s
toolbox-867944dc-7n79s               1/1     Running   0          33s
```

## Freeze a namespace

The webhook looks only at namespaces that carry its label. On a holiday it refuses a change and names the way through:

```console
$ kubectl label namespace shop tatar-ncf.github.io/change-freeze=enforce
namespace/shop labeled
$ kubectl -n shop scale deployment web --replicas=5
Error from server (Forbidden): admission webhook "enforce.change-freeze.tatar-ncf.github.io" denied the request: Бүген Сабан туе — «shop» мәйданында үзгәрешләр тыела. Ашыгыч булса, объектка «tatar-ncf.github.io/break-glass» искәрмәсен куй (сәбәбе белән). / Today is Sabantuy: changes in namespace "shop" are frozen. For an emergency, annotate the object with "tatar-ncf.github.io/break-glass" and the reason.
```

An annotation with the reason lets the change through, and the warning repeats the reason:

```console
$ kubectl -n shop annotate deployment web tatar-ncf.github.io/break-glass='INC-42: payments down'
Warning: Бүген Сабан туе — тыюны «tatar-ncf.github.io/break-glass» искәрмәсе узып китте: INC-42: payments down / Today is Sabantuy: the "tatar-ncf.github.io/break-glass" annotation let this change through the freeze: INC-42: payments down
deployment.apps/web annotated
$ kubectl -n shop scale deployment web --replicas=5
deployment.apps/web scaled
```

## Use ayda

The pod `toolbox` has `ayda` and `kubectl`, and acts with its own service account. The value `toolbox.role` decides what that account may do in all namespaces: `view`, `edit` or `admin`, the cluster roles that Kubernetes itself defines. With the default, `view`, `ayda` lists a deployment but cannot delete it, and it cannot read Secrets:

```console
$ kubectl -n tatarnetes exec deploy/toolbox -- ayda күрсәт урнаштыру -n shop
NAME   READY   UP-TO-DATE   AVAILABLE   AGE
web    5/5     5            5           28s
$ kubectl -n tatarnetes exec deploy/toolbox -- kubectl delete deployment web -n shop
Error from server (Forbidden): deployments.apps "web" is forbidden: User "system:serviceaccount:tatarnetes:toolbox" cannot delete resource "deployments" in API group "apps" in the namespace "shop"
```

## Open Headlamp

Headlamp runs in the tenant and asks each user for a token of the cluster. Without one it shows only the login page. The token of the toolbox gives the rights of `toolbox.role`:

```bash
kubectl -n tatarnetes create token toolbox
```

With an empty `host` Headlamp has only a Service, so an administrator of the platform reaches it with `kubectl port-forward service/<release> 8080:80` in the tenant's namespace. The roles of a tenant do not allow port forwarding. With a host name it gets an Ingress for HTTPS.

Headlamp acts for every visitor with whatever credentials its kubeconfig holds, so it must not get the administrator's. An init container copies the address and the CA of the cluster out of the Secret into a kubeconfig without credentials, and only that file reaches the Headlamp container.

## How it is installed

The webhook has to run where the API server that calls it can reach it, so the webhook and the toolbox go into the tenant's cluster. The application renders a `HelmRelease` for each, with the cluster's kubeconfig Secret in `spec.kubeConfig`; Cozystack installs the addons of its own Kubernetes application in the same way. Headlamp and the two sites need no rights in the cluster and stay in the tenant.

The releases in the cluster are always called `tatarnetes-freeze` and `tatarnetes-toolbox`, in the namespace `tatarnetes`, so a cluster takes one Tatarnetes. Removing the application removes both, and the webhook configuration with them.

## Work on the catalog

`make gen` writes the application definitions from each chart's `values.schema.json` and logo. `make check` renders every chart, runs `cozypkg validate`, compares the references with the components, and then breaks each checked thing on purpose to see the check fail. It needs `helm`, PyYAML and `cozypkg`.

`tools/sandbox-e2e.sh` installs the applications into a tenant of a live Cozystack without connecting the repository: a pod serves the charts, and `ExternalArtifact` objects in the tenant's namespace announce them. The script installs the workbench, removes it, installs the three applications, and then checks the freeze, `ayda`, the login of Headlamp and the pages. Its header lists the variables it needs.

To release, push the tag, wait for `release.yml` to publish the webhook's image, and run `gh workflow run publish.yml --ref main -f tag=<tag>`.
