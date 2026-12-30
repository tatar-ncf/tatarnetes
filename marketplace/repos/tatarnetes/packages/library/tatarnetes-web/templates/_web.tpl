{{- define "tatarnetes-web.selector" -}}
app.kubernetes.io/name: {{ .Chart.Name }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{- define "tatarnetes-web.labels" -}}
{{ include "tatarnetes-web.selector" . }}
app.kubernetes.io/version: {{ .Chart.Version | replace "+" "_" | quote }}
app.kubernetes.io/part-of: tatarnetes
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{- define "tatarnetes-web.service" -}}
apiVersion: v1
kind: Service
metadata:
  name: {{ .Release.Name }}
  labels: {{- include "tatarnetes-web.labels" . | nindent 4 }}
spec:
  selector: {{- include "tatarnetes-web.selector" . | nindent 4 }}
  ports:
    - {name: http, port: 80, targetPort: http}
{{- end }}

{{- /*
The Ingress of an application, only when a host is given. The class, the
issuer and the wildcard certificate are the platform's: the engine puts them
into _namespace and _cluster. Plain HTTP is redirected to HTTPS.
*/}}
{{- define "tatarnetes-web.ingress" -}}
{{- if .Values.host }}
{{- $ns := .Values._namespace | default dict }}
{{- $cluster := .Values._cluster | default dict }}
{{- $class := $ns.ingress | default "" }}
{{- $wildcard := index $cluster "wildcard-secret-name" | default "" }}
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: {{ .Release.Name }}
  labels: {{- include "tatarnetes-web.labels" . | nindent 4 }}
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "3600"
    {{- if not $wildcard }}
    {{- if eq (index $cluster "solver" | default "http01") "http01" }}
    acme.cert-manager.io/http01-ingress-ingressclassname: {{ $class | quote }}
    {{- end }}
    cert-manager.io/cluster-issuer: {{ index $cluster "issuer-name" | default "letsencrypt-prod" }}
    {{- end }}
spec:
  {{- with $class }}
  ingressClassName: {{ . | quote }}
  {{- end }}
  tls:
    - hosts: [{{ .Values.host | quote }}]
      {{- if not $wildcard }}
      secretName: {{ .Release.Name }}-tls
      {{- end }}
  rules:
    - host: {{ .Values.host | quote }}
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: {{ .Release.Name }}
                port: {name: http}
{{- end }}
{{- end }}

{{- /*
The site with the handbook and the labs: one image, two applications that
open it on different pages. Takes a dict: root, the context of the chart, and
start, the page that / leads to.
*/}}
{{- define "tatarnetes-web.site" -}}
{{- $root := .root }}
apiVersion: v1
kind: ConfigMap
metadata:
  name: {{ $root.Release.Name }}-nginx
  labels: {{- include "tatarnetes-web.labels" $root | nindent 4 }}
data:
  # One worker: "auto" starts one for each core of the node, and on a large
  # node they do not fit into the memory limit.
  nginx.conf: |
    worker_processes 1;
    error_log /dev/stderr warn;
    pid /tmp/nginx.pid;
    events { worker_connections 1024; }
    http {
      include /etc/nginx/mime.types;
      default_type application/octet-stream;
      client_body_temp_path /tmp/client_body;
      proxy_temp_path /tmp/proxy;
      fastcgi_temp_path /tmp/fastcgi;
      uwsgi_temp_path /tmp/uwsgi;
      scgi_temp_path /tmp/scgi;
      access_log off;
      sendfile on;
      gzip_static on;
      server {
        listen 8080;
        root /usr/share/nginx/html;
        absolute_redirect off;
        add_header Cache-Control no-cache always;
        add_header X-Content-Type-Options nosniff always;
        add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'" always;
        location = / { return 302 /{{ .start }}; }
      }
    }
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ $root.Release.Name }}
  labels: {{- include "tatarnetes-web.labels" $root | nindent 4 }}
spec:
  replicas: {{ $root.Values.replicas }}
  selector:
    matchLabels: {{- include "tatarnetes-web.selector" $root | nindent 6 }}
  template:
    metadata:
      labels: {{- include "tatarnetes-web.selector" $root | nindent 8 }}
    spec:
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        runAsUser: 101
        runAsGroup: 101
        seccompProfile: {type: RuntimeDefault}
      containers:
        - name: site
          image: {{ $root.Files.Get "images/site.tag" | trim | quote }}
          ports:
            - {name: http, containerPort: 8080}
          readinessProbe:
            httpGet: {path: /{{ .start }}, port: http}
          livenessProbe:
            httpGet: {path: /{{ .start }}, port: http}
            initialDelaySeconds: 10
          resources:
            requests: {cpu: 10m, memory: 16Mi}
            limits: {cpu: 100m, memory: 64Mi}
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities: {drop: [ALL]}
          volumeMounts:
            - {name: tmp, mountPath: /tmp}
            - {name: nginx, mountPath: /etc/nginx/nginx.conf, subPath: nginx.conf, readOnly: true}
      volumes:
        - {name: tmp, emptyDir: {}}
        - {name: nginx, configMap: {name: {{ $root.Release.Name }}-nginx}}
{{- end }}
