# Install Tatarnetes

Tatarnetes is Kubernetes in Tatar. `ayda` is a wrapper around `kubectl` that
takes commands in Tatar and English and answers in Tatar. The change freeze is
an admission webhook that keeps chosen namespaces unchanged on Tatar holidays,
with messages in Tatar and English. A plugin translates the web interface
Headlamp. This page installs all of them, on a cluster and on your computer. You
do not need to read Tatar to follow it.

## What you will get

| Application | What it does | Cozystack | Any Kubernetes | Your own computer |
| --- | --- | --- | --- | --- |
| Tatarnetes | The change freeze, a pod with `ayda`, and Headlamp, for one cluster | yes | in three parts, with Helm | no, it needs a cluster |
| Tatarnetes Handbook | The documentation as a site | yes | yes, with Helm | [on the web](https://tatar-ncf.github.io/tatarnetes/) |
| Tatarnetes Lab | Five exercises with `ayda` and the freeze in the browser | yes | yes, with Helm | [on the web](https://tatar-ncf.github.io/tatarnetes/labs/) |
| Tatarnetes Workbench | The three above in one order | yes | no, it uses Flux and the catalog of Cozystack; install the charts | no |
| `ayda` | The wrapper around `kubectl` | in the pod `toolbox` | in the pod `toolbox` | yes, on Linux and macOS |

To see what it is about without installing anything, open the
[labs](https://tatar-ncf.github.io/tatarnetes/labs/).

## In Cozystack

[Cozystack](https://cozystack.io) is a platform for building clouds. Its
administrator connects catalogs of applications, and its tenants order from
them.

### Prerequisites

- Cozystack 1.7.1 or later. Earlier versions cannot connect a catalog this way.
  The commands on this page ran on 1.8.1.
- To connect the catalog, a kubeconfig of the platform's administrator. To order
  from it, the kubeconfig of a tenant, or the role `super-admin` in it. The role
  `admin` covers only the applications that come with Cozystack.
- For the application Tatarnetes, a Kubernetes cluster that the tenant has
  ordered in Cozystack (the application `Kubernetes`). The handbook and the lab
  need no cluster.
- Room for the applications: in the tenant's cluster the webhook runs two pods that
  request 10m of CPU and 32 MiB of memory each, and the toolbox one more. In the
  tenant Headlamp requests 10m and 64 MiB, and each site less than that. None of
  them needs a volume.

### Get cozypkg and flux

You need `cozypkg`, the package tool of Cozystack, and the `flux` command line
tool, which `cozypkg` runs to download the catalog. Take `cozypkg` from the
latest Cozystack release even if your platform is older. The commands put both
programs into `~/.local/bin`.

On Linux (for an ARM machine, set `ARCH=arm64`):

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

On macOS (for an Intel Mac, set `ARCH=amd64`):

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

Each check has to print `OK`. Then `cozypkg --version` prints
`cozypkg version v1.8.1`, and `flux --version` prints `flux version 2.10.2`.

### Connect the catalog (administrator)

Do this once for the whole platform, with the kubeconfig of its administrator:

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

The platform now knows the catalog, but tenants do not see it yet. A `Package`
offers its applications to them:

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

The API server of Cozystack then restarts to learn the new kinds, which takes up
to three minutes. Wait until it lists them and the restart is over:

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

**Do not press Enter through the questions of `cozypkg add`.** The output above
suggests `cozypkg add tatarnetes.apps`, which creates the same `Package`. In
v1.8.1 it first asks for a variant of every platform package that is mentioned
anywhere in the dependencies and is not installed, whether the catalog needs it
or not:

```text
PackageSource: cozystack.keycloak
Available variants:
  1. default
Select variant [1]:
```

Enter means yes. On a platform without OIDC you would install Keycloak, its
operator, and `cozystack.cozyplane-cilium-crds`, which belongs to another
network plugin. If you see such a question, press Ctrl-C: nothing is created
until the last one is answered. Then use the manifest.

`tap` does not verify signatures. The catalog is signed by the workflow that
built it, and [cosign](https://docs.sigstore.dev/cosign/system_config/installation/)
verifies that before you connect it:

```bash
cosign verify ghcr.io/tatar-ncf/tatarnetes/catalog:v1.38.0-tatar.2 \
  --certificate-identity https://github.com/tatar-ncf/tatarnetes/.github/workflows/publish.yml@refs/heads/main \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

### Order the applications (tenant)

In the dashboard, open the marketplace of your tenant, choose Tatarnetes and
enter the name of one of your Kubernetes clusters in `cluster`. The handbook and
the lab need no settings.

The same with manifests, for a tenant called `example` whose cluster is called
`apps`. `today` pretends that it is Sabantuy, a Tatar summer festival, so that
you can see the freeze at once. Leave `freeze` out for normal use:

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

The order is ready when `READY` is `True`, usually within a minute:

```bash
kubectl -n tenant-example get tatarnetesclusters,tatarneteshandbooks,tatarneteslabs
```

A cluster takes one Tatarnetes, because the parts inside it always have the same
names.

### Use the cluster

The webhook and `ayda` are now in the cluster `apps`, in the namespace
`tatarnetes`. Get the kubeconfig of that cluster:

```bash
kubectl -n tenant-example get tenantsecret kubernetes-apps-admin-kubeconfig \
  -o go-template='{{index .data "admin.conf" | base64decode}}' > apps.kubeconfig
```

Then go to
[Try the change freeze](#try-the-change-freeze) and run its commands with
`export KUBECONFIG=$PWD/apps.kubeconfig`.

### Open Headlamp, the handbook and the lab

They run in the tenant, not in the cluster `apps`. Give each a name of its own,
which has to point to the ingress of your tenant. The administrator knows which
names do:

```bash
kubectl -n tenant-example patch tatarnetesclusters demo --type merge -p '{"spec":{"host":"tatarnetes.example.org"}}'
kubectl -n tenant-example patch tatarneteslabs demo --type merge -p '{"spec":{"host":"lab.example.org"}}'
```

They get certificates from cert-manager and are then at
<https://tatarnetes.example.org> and <https://lab.example.org>. The handbook takes
a `host` in the same way.

Headlamp asks for a token of the cluster `apps`. This one has the rights of the
toolbox, which by default may look at everything except Secrets:

```bash
kubectl --kubeconfig apps.kubeconfig -n tatarnetes create token toolbox
```

Without a name, only an administrator of the platform can look at these pages,
because the roles of a tenant do not include port forwarding:

```bash
kubectl -n tenant-example port-forward service/tatarnetes-demo 8080:80
```

Headlamp is then at <http://localhost:8080>. The Services of the sites are
`tatarnetes-handbook-demo` and `tatarnetes-lab-demo`.

### Update

Take the current `cozypkg`, run `tap` with the new tag, and look at the
revision that the platform has downloaded:

```bash
kubectl -n cozy-system get ocirepository tap-tatarnetes-catalog \
  -o jsonpath='{.spec.ref.tag}{"\n"}{.status.artifact.revision}{"\n"}'
```

```text
v1.38.0-tatar.2
sha256:d92979c9802a6544ecf013db7b56d1cb12b8706250ffa2ea2f72dd70dd9d754b
```

Right after `tap` the second line may still show the previous digest. Repeat
the command until it changes, which took a few seconds in our test. The orders
of the tenants are then updated by themselves; there is nothing to add again.

### Remove

Tenants delete their orders first:

```bash
kubectl -n tenant-example delete tatarnetes.apps.cozystack.io demo
kubectl -n tenant-example delete tatarneteshandbook demo
kubectl -n tenant-example delete tatarneteslab demo
```

Then the administrator removes the package and disconnects the catalog.
`cozypkg del` asks for a confirmation:

```bash
cozypkg del tatarnetes.apps
cozypkg untap tatarnetes.apps
```

In the tenant's cluster the empty namespace `tatarnetes` stays; delete it with
`kubectl delete namespace tatarnetes`. If you remove the package while there are
orders, they keep running, but nobody can see or delete them through
`apps.cozystack.io` any more.

## On any Kubernetes

You need `kubectl`, [Helm](https://helm.sh/docs/intro/install/) 3.8 or later,
and the rights of a cluster administrator, because the webhook is registered for
the whole cluster. Cozystack, Flux and cert-manager are not needed. The commands
below ran on Kubernetes 1.38 in [kind](https://kind.sigs.k8s.io/).

### Install the change freeze and ayda

`today` pretends that it is Sabantuy, so that you can see the freeze at once.
Leave it out for normal use:

```bash
helm install tatarnetes-freeze oci://ghcr.io/tatar-ncf/charts/tatarnetes-freeze --version 1.38.0-tatar.2 \
  --namespace tatarnetes --create-namespace --set today=2026-06-20 --wait
helm install tatarnetes-toolbox oci://ghcr.io/tatar-ncf/charts/tatarnetes-toolbox --version 1.38.0-tatar.2 \
  --namespace tatarnetes --wait
```

### Try the change freeze

The webhook looks only at namespaces that carry its label:

```bash
kubectl create namespace shop
kubectl -n shop create deployment web --image=nginx:1.29-alpine
kubectl label namespace shop tatar-ncf.github.io/change-freeze=enforce
kubectl -n shop scale deployment web --replicas=2
```

```text
Error from server (Forbidden): admission webhook "enforce.change-freeze.tatar-ncf.github.io" denied the request: … / Today is Sabantuy: changes in namespace "shop" are frozen. For an emergency, annotate the object with "tatar-ncf.github.io/break-glass" and the reason.
```

In an emergency, write down the reason, and the change goes through with a
warning that repeats it:

```bash
kubectl -n shop annotate deployment web tatar-ncf.github.io/break-glass='INC-42: payments down'
kubectl -n shop scale deployment web --replicas=2
```

`ayda` in the toolbox understands Tatar and shows what kubectl shows. This is
`kubectl get deployments`:

```bash
kubectl -n tatarnetes exec deploy/toolbox -- ayda күрсәт урнаштыру -n shop
```

```text
NAME   READY   UP-TO-DATE   AVAILABLE   AGE
web    2/2     2            2           40s
```

The toolbox may only look. `--set role=edit` or `--set role=admin` at its
installation gives it more rights, in all namespaces. Afterwards,
`kubectl delete namespace shop` removes the example.

### Install Headlamp

[Headlamp](https://headlamp.dev) has a chart of its own. These settings give it
our image, which contains the Tatar plugin, and take away the administrator's
rights that the chart would grant to it, so that every visitor has to log in:

```bash
helm install headlamp headlamp --repo https://kubernetes-sigs.github.io/headlamp/ --version 0.47.0 \
  --namespace tatarnetes --create-namespace --wait \
  --set image.registry=ghcr.io,image.repository=tatar-ncf/tatarnetes-headlamp,image.tag=v1.38.0-tatar.2 \
  --set clusterRoleBinding.create=false
kubectl -n tatarnetes create token toolbox
kubectl -n tatarnetes port-forward service/headlamp 8080:80
```

Open <http://localhost:8080> and log in with the token that the second command
has printed. It has the rights of the toolbox, so install the toolbox first.

### Install the handbook and the lab

```bash
helm install handbook oci://ghcr.io/tatar-ncf/charts/tatarnetes-handbook --version 1.38.0-tatar.2 \
  --namespace tatarnetes --create-namespace --wait
helm install lab oci://ghcr.io/tatar-ncf/charts/tatarnetes-lab --version 1.38.0-tatar.2 \
  --namespace tatarnetes --wait
kubectl -n tatarnetes port-forward service/lab 8080:80
```

Open <http://localhost:8080>. The handbook is at `service/handbook`. The value
`host` publishes a site under a name of your own, over HTTPS only, and needs an
ingress controller and cert-manager.

### Remove

```bash
helm uninstall lab handbook headlamp tatarnetes-toolbox tatarnetes-freeze --namespace tatarnetes
kubectl delete namespace tatarnetes
```

Labels on your own namespaces stay and do nothing without the webhook.

## On your own computer

`ayda` is a set of shell scripts for Linux and macOS. It needs `bash` and runs
the `kubectl` that you have, so install
[kubectl](https://kubernetes.io/docs/tasks/tools/) first.

### With krew

If you use [krew](https://krew.sigs.k8s.io/), the plugin manager of kubectl, it
verifies the checksum for you:

```bash
kubectl krew install --manifest-url=https://github.com/tatar-ncf/tatarnetes/releases/download/v1.38.0-tatar.2/ayda.yaml
kubectl ayda ярдәм
```

`ярдәм` is help. `ayda` speaks Tatar unless you run
`export AYDA_LANG=en`, and then it speaks English. To remove it, run `kubectl krew uninstall ayda`.

### Without krew

```bash
cd "$(mktemp -d)"
curl -fsSLO https://github.com/tatar-ncf/tatarnetes/releases/download/v1.38.0-tatar.2/tatarnetes-v1.38.0-tatar.2.tar.gz
curl -fsSLO https://github.com/tatar-ncf/tatarnetes/releases/download/v1.38.0-tatar.2/ayda.yaml
grep sha256: ayda.yaml
sha256sum tatarnetes-v1.38.0-tatar.2.tar.gz   # on macOS: shasum -a 256
```

The checksum is in the manifest for krew. If the last two commands print the
same value, unpack the archive and link `ayda` into `~/.local/bin`:

```bash
mkdir -p ~/.local/share/tatarnetes
tar -xzf tatarnetes-v1.38.0-tatar.2.tar.gz -C ~/.local/share/tatarnetes
bash ~/.local/share/tatarnetes/install.sh
cd - && export PATH="$HOME/.local/bin:$PATH"
ayda ярдәм
```

To remove it, delete `~/.local/bin/ayda` and `~/.local/share/tatarnetes`.

## When it does not work

**`cozypkg tap` fails with `exec: "flux": executable file not found in $PATH`.**
`cozypkg` downloads catalogs with the `flux` program. Install it as shown in
[Get cozypkg and flux](#get-cozypkg-and-flux).

**`cozypkg add` asks about Keycloak or another package you did not order.**
Press Ctrl-C and create the `Package` from the manifest above. If you have
answered the questions already, `kubectl get packages` shows what was created.
Delete what your platform did not have before, for example:

```bash
kubectl delete packages.cozystack.io cozystack.keycloak-operator cozystack.keycloak
```

Do not use `cozypkg del` for this. It also deletes every package that names
Keycloak as a dependency, and one of them is `cozystack.cozystack-engine`, the
core of the platform.

**The catalog is connected, but the applications do not appear.** Look at the
download, the catalog and the package, in this order:

```bash
kubectl -n cozy-system get ocirepository tap-tatarnetes-catalog
kubectl get packagesource tatarnetes.apps
kubectl get package tatarnetes.apps
```

The first one that is not `True` in the column `READY` says why in `STATUS`. If
the package does not exist, only `tap` has run: create the `Package`.

**`kubectl apply` answers `no matches for kind` or `the backend attempted to
redirect this request`.** The API server of Cozystack is restarting, which it
does whenever applications are added or removed. Try again after a few minutes.

**An order is refused with `Forbidden`.** Your role in the tenant is not enough. The
role `admin` covers only the applications that come with Cozystack; ask for
`super-admin`, or use the kubeconfig of the tenant.

**The order does not become ready.** Its conditions say why:

```bash
kubectl -n tenant-example get tatarnetesclusters demo -o jsonpath='{range .status.conditions[*]}{.type}={.status}: {.message}{"\n"}{end}'
```

**The order is ready, but nothing appears in the cluster.** Check the name in
`cluster`. A wrong name does not make the order fail. An administrator sees the
reason in the list of releases:

```bash
kubectl -n tenant-example get helmreleases
```

```text
could not get KubeConfig secret 'tenant-example/kubernetes-apps-admin-kubeconfig'
```

**The freeze lets every change through.** It acts only on a holiday, or on the
day given as `today`, and only in namespaces with its label. Check the label and
the pods of the webhook:

```bash
kubectl get namespace shop --show-labels
kubectl -n tatarnetes get pods
```

If the webhook cannot be reached, changes are let through as well.

**A change is refused, and it is urgent.** Annotate the object with the reason,
as shown in [Try the change freeze](#try-the-change-freeze), or switch the
namespace off with
`kubectl label namespace shop tatar-ncf.github.io/change-freeze-`.

**`ayda` or Headlamp answers `Forbidden`.** The toolbox may only look by
default. Give it another `role`, or use the token of an account that has the
rights you need.

**`ayda` refuses to work and talks about tea.** Several times a day it pauses
for a tea break. `AYDA_NO_TEA=1` before the command skips it.

**Helm or the pod cannot download from ghcr.io.** Everything here is public and
needs no login. An expired login that is still stored on your machine is refused
nevertheless. Remove it with `helm registry logout ghcr.io` and
`docker logout ghcr.io`.

**`kubectl port-forward` says that the address is already in use.** Something on
your machine uses port 8080. Take another one, for example `18080:80`, and open
<http://localhost:18080>.
