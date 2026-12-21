#!/usr/bin/env bash
set -euo pipefail
set +x
group=forma-rg
env=forma-env
name=forma-private
image=ghcr.io/iemprobably-hadi/forma-converter-aca:azure-v1
[[ "$(az account show --query name -o tsv)" == "Azure for Students" ]] || { echo 'Select Azure for Students first.'; exit 1; }
domain=$(az containerapp env show -n "$env" -g "$group" --query properties.defaultDomain -o tsv)
[[ "$domain" == *.germanywestcentral.azurecontainerapps.io ]] || { echo 'Unexpected environment domain'; exit 1; }
existing=$(az containerapp list -g "$group" --query "[?name=='$name'].name" -o tsv)
if [[ -n "$existing" ]]; then
  echo "Already created. Check https://$name.$domain"
  exit 0
fi
token=$(curl -fsS 'https://ghcr.io/token?service=ghcr.io&scope=repository:iemprobably-hadi/forma-converter-aca:pull' | python3 -c 'import sys,json; print(json.load(sys.stdin)["token"])') || { echo 'Make the Forma package public in GitHub Packages first.'; exit 1; }
curl -fsSI -H "Authorization: Bearer $token" -H 'Accept: application/vnd.docker.distribution.manifest.v2+json, application/vnd.oci.image.manifest.v1+json, application/vnd.oci.image.index.v1+json' https://ghcr.io/v2/iemprobably-hadi/forma-converter-aca/manifests/azure-v1 >/dev/null || { echo 'Image unavailable. Check GitHub Actions and package visibility.'; exit 1; }
unset token
read -rsp 'New Forma password (32+ letters and digits, save in a password manager): ' pw </dev/tty
echo
[[ "$pw" =~ ^[a-zA-Z0-9]{32,100}$ ]] || { echo 'Use 32 to 100 letters and digits.'; exit 1; }
trap 'unset pw' EXIT
az containerapp create -g "$group" -n "$name" --environment "$env" \
 --image "$image" --ingress external --target-port 8765 --transport http \
 --cpu 1 --memory 2Gi --min-replicas 0 --max-replicas 1 \
 --secrets "forma-password=$pw" \
 --env-vars FORMA_CLOUD=1 "FORMA_HOST=$name.$domain" FORMA_PASSWORD=secretref:forma-password \
 --only-show-errors --output none
url="https://$name.$domain"
for retry in {1..12}; do
  status=$(curl -s -o /dev/null --max-time 15 -w '%{http_code}' "$url/" || true)
  if [[ "$status" == 401 ]]; then
    if printf 'user = "hadi:%s"\n' "$pw" | curl --config - -fsS --max-time 20 "$url/" | grep 'data-azure="on"' >/dev/null; then
      echo "Verified $url  Username: hadi"
      exit 0
    fi
  elif [[ "$status" == 200 ]]; then
    az containerapp ingress disable -n "$name" -g "$group" -o none
    echo 'Anonymous access detected. Ingress disabled.'
    exit 1
  fi
  sleep 5
done
echo 'Login check incomplete. Inspect the revision status in Azure.'
exit 1
