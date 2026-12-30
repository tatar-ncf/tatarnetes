#!/usr/bin/env bash
# Installs the applications into a tenant of a real Cozystack and checks that
# they do their job in a Kubernetes cluster of that tenant. It creates nothing
# outside of the tenant's namespace and the target cluster.
#
#   sandbox-e2e.sh up      publish the charts to the tenant, install the
#                          workbench, remove it, install the three applications
#   sandbox-e2e.sh check   the freeze, ayda, Headlamp's login and the pages
#   sandbox-e2e.sh down    remove everything that up made
#
# There is no tap in a tenant: the charts of the staged tree are served by a pod
# and announced as ExternalArtifacts in the tenant's namespace. See
# sandbox-stage.py for what differs from the published tree.
#
#   TENANT         namespace of the tenant
#   TENANT_KUBECTL kubectl for the Cozystack cluster, with --context
#   TARGET_CONFIG  administrator's kubeconfig of the target cluster, usable here
#   TARGET_ADDRESS host:port of its API as the Cozystack cluster reaches it
#   CLUSTER        name of the target cluster (tatarnetes)
#   SITE           directory that make -C lab site wrote (../_site)
#   PLUGIN         the plugin's archive from a release of tatarnetes-ui
#
# The nodes of the target cluster need the image ghcr.io/tatar-ncf/tatarnetes-toolbox:dev.
set -euo pipefail

CLUSTER=${CLUSTER:-tatarnetes}
SITE=${SITE:-$(dirname "$0")/../../_site}
: "${TENANT:?}" "${TENANT_KUBECTL:?}" "${TARGET_CONFIG:?}" "${TARGET_ADDRESS:?}"
cd "$(dirname "$0")/.."

MARK=tatarnetes.sandbox/made-by=sandbox-e2e
SECRET=kubernetes-$CLUSTER-admin-kubeconfig
ARTIFACTS=tatarnetes-artifacts
HOLIDAY=2026-06-20 # Sabantuy, a verified date of data/holidays.tt
BREAK=tatar-ncf.github.io/break-glass
APPS=(tatarnetes tatarnetes-handbook tatarnetes-lab)
work=$(mktemp -d)
forwards=()
fails=0

finish() {
	[ ${#forwards[@]} -eq 0 ] || kill "${forwards[@]}" 2>/dev/null || true
	rm -rf "$work"
}
trap finish EXIT

read -ra tenant_kubectl <<<"$TENANT_KUBECTL"
tenant() { "${tenant_kubectl[@]}" -n "$TENANT" "$@"; }
target() { kubectl --kubeconfig "$TARGET_CONFIG" "$@"; }
person() { target --as=alsu --as-group=system:authenticated "$@"; }
helm_tenant() { helm --kubeconfig "$work/tenant" -n "$TENANT" "$@"; }

step() { printf '\n== %s\n' "$*"; }
ok() { echo "  ok   $*"; }
fail() { echo "  FAIL $*"; fails=$((fails + 1)); }

# refused <description> <pattern> <command...>
refused() {
	local what=$1 pattern=$2 out
	shift 2
	if out=$("$@" 2>&1); then
		fail "$what: went through"
	elif grep -Eq "$pattern" <<<"$out"; then
		ok "$what: refused"
	else
		fail "$what: failed for another reason: $out"
	fi
}

# passes <description> <pattern> <command...>
passes() {
	local what=$1 pattern=$2 out
	shift 2
	if out=$("$@" 2>&1) && grep -Eq "$pattern" <<<"$out"; then
		ok "$what"
	else
		fail "$what: $out"
	fi
}

tenant_config() {
	"${tenant_kubectl[@]}" config view --raw --minify --flatten >"$work/tenant"
}

# The Secret that a Cozystack Kubernetes application makes for its cluster.
make_kubeconfig_secret() {
	local key args=()
	sed "s#server: .*#server: https://$TARGET_ADDRESS#" "$TARGET_CONFIG" >"$work/admin"
	for key in admin.conf admin.svc super-admin.conf super-admin.svc; do
		args+=("--from-file=$key=$work/admin")
	done
	tenant create secret generic "$SECRET" "${args[@]}" --dry-run=client -o yaml | tenant apply -f - >/dev/null
	tenant label secret "$SECRET" "$MARK" --overwrite >/dev/null
}

serve_artifacts() {
	local component chart digest
	tools/stage.sh "$work/staged" dev >/dev/null
	tools/sandbox-stage.py "$work/staged/tatarnetes/packages" "$TENANT" "http://$ARTIFACTS.$TENANT.svc"
	mkdir -p "$work/files" "$work/plugins"
	tar -czf "$work/files/site.tgz" -C "$SITE" .
	cp "${PLUGIN:?}" "$work/files/plugin.tgz"
	for chart in "$work"/staged/tatarnetes/packages/{apps,system}/*/; do
		component=$(basename "$chart")
		tar -czf "$work/files/$component.tgz" -C "$(dirname "$chart")" "$component"
	done

	tenant apply -f - >/dev/null <<-YAML
		apiVersion: v1
		kind: Pod
		metadata:
		  name: $ARTIFACTS
		  labels: {app.kubernetes.io/name: $ARTIFACTS, tatarnetes.sandbox/made-by: sandbox-e2e}
		spec:
		  automountServiceAccountToken: false
		  terminationGracePeriodSeconds: 1
		  securityContext: {runAsNonRoot: true, runAsUser: 101, fsGroup: 101, seccompProfile: {type: RuntimeDefault}}
		  containers:
		    - name: files
		      image: nginxinc/nginx-unprivileged:1.27-alpine
		      ports: [{containerPort: 8080}]
		      resources: {requests: {cpu: 5m, memory: 16Mi}, limits: {cpu: 50m, memory: 64Mi}}
		      securityContext: {allowPrivilegeEscalation: false, capabilities: {drop: [ALL]}}
		      volumeMounts: [{name: files, mountPath: /usr/share/nginx/html}]
		  volumes: [{name: files, emptyDir: {}}]
		---
		apiVersion: v1
		kind: Service
		metadata:
		  name: $ARTIFACTS
		  labels: {tatarnetes.sandbox/made-by: sandbox-e2e}
		spec:
		  selector: {app.kubernetes.io/name: $ARTIFACTS}
		  ports: [{port: 80, targetPort: 8080}]
	YAML
	tenant wait --for=condition=Ready "pod/$ARTIFACTS" --timeout=2m >/dev/null
	tar -cf - -C "$work/files" . | tenant exec -i "$ARTIFACTS" -- tar -xf - -C /usr/share/nginx/html

	for chart in "$work"/files/tatarnetes*.tgz; do
		component=$(basename "$chart" .tgz)
		digest=sha256:$(sha256sum "$chart" | cut -d' ' -f1)
		tenant apply -f - >/dev/null <<-YAML
			apiVersion: source.toolkit.fluxcd.io/v1
			kind: ExternalArtifact
			metadata:
			  name: tatarnetes-apps-default-$component
			  labels: {tatarnetes.sandbox/made-by: sandbox-e2e}
			spec: {}
		YAML
		now=$(date -u +%Y-%m-%dT%H:%M:%SZ)
		tenant patch externalartifact "tatarnetes-apps-default-$component" --subresource=status --type=merge -p "$(
			cat <<-JSON
				{"status": {
				  "artifact": {"url": "http://$ARTIFACTS.$TENANT.svc/$component.tgz", "path": "$component.tgz", "digest": "$digest",
				    "revision": "sandbox@$digest", "lastUpdateTime": "$now", "size": $(stat -c %s "$chart")},
				  "conditions": [{"type": "Ready", "status": "True", "reason": "Sandbox", "message": "sandbox-e2e.sh", "lastTransitionTime": "$now"}]}}
			JSON
		)" >/dev/null
	done
}

releases_ready() { # <name...>
	local name
	for name in "$@"; do
		if tenant wait --for=condition=Ready "helmrelease/$name" --timeout=6m >/dev/null; then
			ok "HelmRelease $name is ready"
		else
			fail "HelmRelease $name: $(tenant get helmrelease "$name" -o jsonpath='{.status.conditions[?(@.type=="Ready")].message}')"
		fi
	done
}

install_app() { # <application> [helm arguments]
	local app=$1
	shift
	tenant get secret cozystack-values -o jsonpath='{.data.values\.yaml}' | base64 -d >"$work/platform.yaml"
	helm_tenant upgrade --install "$app-demo" "$work/staged/tatarnetes/packages/apps/$app" -f "$work/platform.yaml" "$@" --wait --timeout 6m >/dev/null
	ok "$app-demo is installed"
}

up() {
	tenant_config
	step "The cluster's Secret and the charts"
	make_kubeconfig_secret
	serve_artifacts
	ok "artifacts: $(tenant get externalartifacts -l "$MARK" -o name | wc -l)"

	step "The workbench: one application orders the others"
	install_app tatarnetes-workbench --set cluster="$CLUSTER"
	releases_ready tatarnetes-workbench-demo-{tatarnetes,handbook,lab}
	releases_ready tatarnetes-workbench-demo-tatarnetes-{freeze,toolbox}
	passes "the webhook is in the cluster" tatarnetes-freeze target get validatingwebhookconfiguration tatarnetes-freeze
	helm_tenant uninstall tatarnetes-workbench-demo --wait --timeout 6m >/dev/null
	tenant wait --for=delete helmrelease/tatarnetes-workbench-demo-tatarnetes-freeze helmrelease/tatarnetes-workbench-demo-tatarnetes-toolbox --timeout=3m >/dev/null 2>&1 || true
	if target get validatingwebhookconfiguration tatarnetes-freeze >/dev/null 2>&1; then
		fail "the webhook is still in the cluster after the workbench is gone"
	else
		ok "removing the workbench removes the webhook from the cluster"
	fi

	step "The applications one by one"
	install_app tatarnetes --set cluster="$CLUSTER" --set freeze.today="$HOLIDAY"
	install_app tatarnetes-handbook
	install_app tatarnetes-lab
	releases_ready tatarnetes-demo-{freeze,toolbox}
}

forward() { # <service> <local port>
	tenant port-forward "service/$1" "$2:80" >/dev/null 2>&1 &
	forwards+=($!)
	for _ in $(seq 50); do
		curl -s -o /dev/null "http://127.0.0.1:$2/" && return
		sleep 0.2
	done
	fail "no answer from $1"
}

status() { curl -s -o /dev/null -w '%{http_code}' "$@"; }

check_freeze() {
	step "The freeze on a real deployment, on Sabantuy"
	target create namespace shop --dry-run=client -o yaml | target apply -f - >/dev/null
	target label namespace shop tatar-ncf.github.io/change-freeze- "$MARK" --overwrite >/dev/null 2>&1
	target -n shop delete deployment web --ignore-not-found --wait >/dev/null
	target create clusterrolebinding tatarnetes-sandbox-alsu --clusterrole=edit --user=alsu --dry-run=client -o yaml | target apply -f - >/dev/null
	target label clusterrolebinding tatarnetes-sandbox-alsu "$MARK" --overwrite >/dev/null
	target -n shop create deployment web --image=registry.k8s.io/pause:3.10 --replicas=2 >/dev/null
	target -n shop rollout status deployment web --timeout=2m >/dev/null
	target label namespace shop tatar-ncf.github.io/change-freeze=enforce >/dev/null
	refused "alsu scales web" "Today is Sabantuy: changes in namespace \"shop\" are frozen" person -n shop scale deployment web --replicas=5
	passes "alsu gives a reason" "annotated" person -n shop annotate deployment web "$BREAK=INC-42: payments down"
	passes "alsu scales web with the reason" "scaled" person -n shop scale deployment web --replicas=5
	passes "web has five ready replicas" "successfully rolled out" target -n shop rollout status deployment web --timeout=2m
}

check_ayda() {
	local ayda=(target -n tatarnetes exec deployment/toolbox -- env AYDA_LANG=en ayda)
	step "ayda in the cluster"
	passes "ayda lists the pods of shop" "web-.*Running" "${ayda[@]}" күрсәт кузаклар -n shop
	passes "ayda explains a deployment's spec" "progressDeadlineSeconds" "${ayda[@]}" аңлат урнаштыру.spec
	refused "ayda with the role view deletes a deployment" "forbidden" "${ayda[@]}" бетер урнаштыру web -n shop
	refused "ayda with the role view reads secrets" "forbidden" "${ayda[@]}" күрсәт серләр -n tatarnetes
}

check_headlamp() {
	local url=http://127.0.0.1:18466 token
	step "Headlamp asks for a token"
	forward tatarnetes-demo 18466
	local api=$url/clusters/$CLUSTER/api/v1
	passes "the page opens without a token" 200 status "$url/"
	passes "the plugin is listed" "plugins/headlamp-plugin" curl -s "$url/plugins"
	passes "its program is the Tatarnetes one" "Tatarnetes" curl -s "$url/plugins/headlamp-plugin/main.js"
	passes "without a token the namespaces are refused" "401|403" status "$api/namespaces"
	passes "with a wrong token too" "401" status -H "Authorization: Bearer nonsense" "$api/namespaces"
	token=$(target -n tatarnetes create token toolbox --duration=10m)
	passes "the toolbox's token lists namespaces" 200 status -H "Authorization: Bearer $token" "$api/namespaces"
	passes "but reads no secrets" 403 status -H "Authorization: Bearer $token" "$api/namespaces/tatarnetes/secrets"
	refused "the administrator's kubeconfig is not in Headlamp's container" "No such file" tenant exec deployment/tatarnetes-demo -c headlamp -- ls /admin
	passes "Headlamp's own kubeconfig has no credentials" "^0$" tenant exec deployment/tatarnetes-demo -c headlamp -- sh -c 'grep -Ec "client-certificate|client-key|token|password" /kube/config || true'
}

check_pages() {
	step "The handbook and the labs"
	forward tatarnetes-handbook-demo 18080
	forward tatarnetes-lab-demo 18081
	passes "the handbook opens on its first page" "Tatarnetes handbook" curl -sL http://127.0.0.1:18080/
	passes "it has the chapter about Cozystack" "Cozystack" curl -s http://127.0.0.1:18080/handbook/cozystack.html
	passes "the labs open on their page" "Tatarnetes labs" curl -sL http://127.0.0.1:18081/
	passes "the labs' program has its type" "application/wasm" curl -sI http://127.0.0.1:18081/labs/lab.wasm
}

down() {
	tenant_config
	local app
	for app in "${APPS[@]}" tatarnetes-workbench; do
		helm_tenant uninstall "$app-demo" --ignore-not-found --wait
	done
	tenant wait --for=delete helmrelease/tatarnetes-demo-freeze helmrelease/tatarnetes-demo-toolbox --timeout=3m || true
	tenant delete externalartifact,pod,service,secret -l "$MARK"
	target delete namespace,clusterrolebinding -l "$MARK"
	target delete namespace tatarnetes --ignore-not-found
}

case ${1:-} in
up) up ;;
check)
	check_freeze
	check_ayda
	check_headlamp
	check_pages
	;;
down) down ;;
*) echo "usage: sandbox-e2e.sh up|check|down" >&2 && exit 64 ;;
esac
echo
echo "$fails failed"
[ "$fails" -eq 0 ]
