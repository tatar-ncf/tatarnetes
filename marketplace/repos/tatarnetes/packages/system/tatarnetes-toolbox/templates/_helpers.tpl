{{- define "toolbox.selector" -}}
app.kubernetes.io/name: tatarnetes-toolbox
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{- define "toolbox.labels" -}}
{{ include "toolbox.selector" . }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}
