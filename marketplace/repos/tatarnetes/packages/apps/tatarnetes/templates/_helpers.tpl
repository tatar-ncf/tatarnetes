{{- /* The chart of another component of this repository. */ -}}
{{- define "tatarnetes.chartRef" -}}
kind: ExternalArtifact
name: tatarnetes-apps-default-{{ . }}
namespace: cozy-system
{{- end }}

{{- define "tatarnetes.kubeconfigSecret" -}}
kubernetes-{{ required "cluster: name a Kubernetes application of this tenant" .Values.cluster }}-admin-kubeconfig
{{- end }}

{{- /*
A release in the tenant's cluster, installed the way Cozystack installs the
addons of a Kubernetes application. Takes a dict: root, component, values.
*/}}
{{- define "tatarnetes.release" -}}
apiVersion: helm.toolkit.fluxcd.io/v2
kind: HelmRelease
metadata:
  name: {{ .root.Release.Name }}-{{ .component | trimPrefix "tatarnetes-" }}
  labels: {{- include "tatarnetes-web.labels" .root | nindent 4 }}
    sharding.fluxcd.io/key: tenants
    cozystack.io/target-cluster-name: kubernetes-{{ .root.Values.cluster }}
spec:
  releaseName: {{ .component }}
  chartRef: {{- include "tatarnetes.chartRef" .component | nindent 4 }}
  kubeConfig:
    secretRef:
      name: {{ include "tatarnetes.kubeconfigSecret" .root }}
      key: super-admin.svc
  targetNamespace: tatarnetes
  storageNamespace: tatarnetes
  interval: 5m
  timeout: 10m
  install:
    createNamespace: true
    remediation:
      retries: -1
  upgrade:
    remediation:
      retries: -1
  values: {{- toYaml .values | nindent 4 }}
{{- end }}
