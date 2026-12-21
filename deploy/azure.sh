#!/usr/bin/env bash
set -euo pipefail
set +x
group=forma-rg
env=forma-env
name=forma-private
umask 077
[[ "$(az account show --query name -o tsv)" == "Azure for Students" ]] || { echo 'Select Azure for Students first.'; exit 1; }
domain=$(az containerapp env show -n "$env" -g "$group" --query properties.defaultDomain -o tsv)
[[ "$domain" == *.germanywestcentral.azurecontainerapps.io ]] || { echo 'Unexpected environment domain'; exit 1; }
existing=$(az containerapp list -g "$group" --query "[?name=='$name'].name" -o tsv)
if [[ -n "$existing" ]]; then
  echo "Already created. Check https://$name.$domain"
  exit 0
fi
sub=$(az account show --query id -o tsv)
reg="formahadi${sub:0:8}"
region=germanywestcentral
az provider register -n Microsoft.ContainerRegistry --wait -o none
az provider register -n Microsoft.ManagedIdentity --wait -o none
others=$(az acr list --query "[?name!='$reg'].name" -o tsv)
if [[ -n "$others" ]]; then
  echo 'Registry already present. Stopping before creating a second one.'
  exit 1
fi
tmp=$(mktemp -d "$HOME/forma.XXXXXXXX")
trap 'unset pw; rm -rf -- "$tmp"' EXIT
cd "$tmp"
export DOCKER_CONFIG="$tmp/auth"
mkdir -p "$DOCKER_CONFIG"
src=https://github.com/iemprobably-hadi/forma/releases/download/cloud-50748262023
echo "Downloading the tested Forma image..."
curl -fsSL --retry 3 "$src/forma.tar.gz" -o forma.tar.gz
echo '265940d2f13953736f3fd24fc80377d39963c02e9feb77ed83309b7b858db01f  forma.tar.gz' | sha256sum -c -
curl -fsSL --retry 3 https://github.com/google/go-containerregistry/releases/download/v0.20.3/go-containerregistry_Linux_x86_64.tar.gz -o crane.tgz
echo '36c67a932f489b3f2724b64af90b599a8ef2aa7b004872597373c0ad694dc059  crane.tgz' | sha256sum -c -
tar xzf crane.tgz crane
gunzip forma.tar.gz
read -rsp 'New Forma password (32+ letters and digits, save in a password manager): ' pw </dev/tty
echo
[[ "$pw" =~ ^[a-zA-Z0-9]{32,100}$ ]] || { echo 'Use 32 to 100 letters and digits.'; exit 1; }
if ! az acr show -g "$group" -n "$reg" -o none 2>/dev/null; then
  read -rp 'Confirm unused Azure for Students 12-month Standard registry allowance. Type YES to create: ' confirm </dev/tty
  [[ "$confirm" == YES ]] || exit 1
  az acr create -g "$group" -n "$reg" -l "$region" --sku Standard --role-assignment-mode rbac -o none
fi
server=$(az acr show -g "$group" -n "$reg" --query loginServer -o tsv)
scope=$(az acr show -g "$group" -n "$reg" --query id -o tsv)
az acr login -n "$reg" --expose-token --query accessToken -o tsv | ./crane auth login "$server" -u 00000000-0000-0000-0000-000000000000 --password-stdin
image="$server/forma:cloud-50748262023"
./crane push forma.tar "$image"
identity=forma-pull
az identity show -n "$identity" -g "$group" -o none 2>/dev/null || az identity create -n "$identity" -g "$group" -l "$region" -o none
principal=$(az identity show -g "$group" -n "$identity" --query principalId -o tsv)
identityId=$(az identity show -g "$group" -n "$identity" --query id -o tsv)
if [[ $(az role assignment list --scope "$scope" --query "[?principalId=='$principal' && roleDefinitionName=='AcrPull'] | length(@)" -o tsv) == 0 ]]; then
  az role assignment create --assignee-object-id "$principal" --assignee-principal-type ServicePrincipal --role AcrPull --scope "$scope" -o none
  sleep 30
fi
az containerapp create -g "$group" -n "$name" --environment "$env" \
 --user-assigned "$identityId" --registry-identity "$identityId" --registry-server "$server" \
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
