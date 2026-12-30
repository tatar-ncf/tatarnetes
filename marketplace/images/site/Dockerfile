# The handbook and the browser labs, served by the applications
# tatarnetes-handbook and tatarnetes-lab, whose charts configure nginx.
# Built from the root of the repository:
#   docker build -f marketplace/images/site/Dockerfile .
FROM --platform=$BUILDPLATFORM golang:1.27 AS build
WORKDIR /src
COPY . .
RUN make -C lab site OUT=/site && find /site -type f ! -name '*.png' ! -name '*.gif' -exec gzip -9 -k {} +

FROM nginxinc/nginx-unprivileged:1.27-alpine
COPY --from=build /site /usr/share/nginx/html
