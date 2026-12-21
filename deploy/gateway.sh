#!/usr/bin/env bash
# Run in Azure Cloud Shell after the Forma container workflow succeeds.
# This adds a metering storage account and a scale-to-zero API. Both can incur usage charges.
set -euo pipefail
set +x
umask 077
group=forma-rg
env=forma-env
region=germanywestcentral
name=forma-api
run=50800227950
[[ "$(az account show --query name -o tsv)" == "Azure for Students" ]] || { echo "Select Azure for Students first"; exit 1; }
domain=$(az containerapp env show -n "$env" -g "$group" --query properties.defaultDomain -o tsv)
[[ "$domain" == lemonbush-e09c7ad8.germanywestcentral.azurecontainerapps.io ]] || exit 1
sub=$(az account show --query id -o tsv)
limit=$(az rest --method get --url "https://management.azure.com/subscriptions/$sub?api-version=2022-12-01" --query subscriptionPolicies.spendingLimit -o tsv)
[[ "$limit" == On ]] || { echo 'The student spending limit must be on.'; exit 1; }
reg="formahadi${sub:0:8}"
meter="formameter${sub:0:8}"
server=$(az acr show -g "$group" -n "$reg" --query loginServer -o tsv)
pull=$(az identity show -n forma-pull -g "$group" --query id -o tsv)
existing=$(az containerapp list -g "$group" --query "[?name=='$name'].name" -o tsv)
if [[ -n "$existing" ]]; then
  echo "Existing API detected. No resource changes. Check its revision and meter before updating."
  az containerapp show -g "$group" -n "$name" --query '[properties.latestReadyRevisionName,properties.template.containers[0].image]' -o tsv
  exit 1
fi
tmp=$(mktemp -d "$HOME/forma-api.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
export DOCKER_CONFIG="$tmp/auth"
mkdir "$DOCKER_CONFIG"
src=https://github.com/iemprobably-hadi/forma/releases/download/cloud-$run
curl -fsSL --retry 3 "$src/forma.tar.gz" -o forma.tar.gz || curl -fsSL --retry 3 -H 'Accept: application/octet-stream' 'https://api.github.com/repos/iemprobably-hadi/forma/releases/assets/915762892' -o forma.tar.gz
echo '72e8f68a13ac1730f661e79603d736e1d72e8dd334b34ccb0345113f79c1e304  forma.tar.gz' | sha256sum -c -
curl -fsSL --retry 3 https://github.com/google/go-containerregistry/releases/download/v0.20.3/go-containerregistry_Linux_x86_64.tar.gz -o crane.tgz
echo '36c67a932f489b3f2724b64af90b599a8ef2aa7b004872597373c0ad694dc059  crane.tgz' | sha256sum -c -
tar xzf crane.tgz crane
gunzip forma.tar.gz
image="$server/forma:cloud-$run"
az acr login -n "$reg" --expose-token --query accessToken -o tsv | ./crane auth login "$server" -u 00000000-0000-0000-0000-000000000000 --password-stdin
./crane push forma.tar "$image"
az provider register -n Microsoft.Storage --wait -o none
az storage account show -g "$group" -n "$meter" -o none 2>/dev/null || az storage account create -g "$group" -n "$meter" -l "$region" --sku Standard_LRS --kind StorageV2 --allow-blob-public-access false --min-tls-version TLS1_2 -o none
account=$(az storage account show -g "$group" -n "$meter" --query id -o tsv)
scope="$account/blobServices/default/containers/forma-meter"
az rest --method put --url "https://management.azure.com$scope?api-version=2023-05-01" --body '{"properties":{"publicAccess":"None"}}' -o none
az identity show -g "$group" -n forma-meter -o none 2>/dev/null || az identity create -g "$group" -n forma-meter -l "$region" -o none
read -r identity client principal < <(az identity show -g "$group" -n forma-meter --query '[id,clientId,principalId]' -o tsv | paste -sd ' ')
if [[ $(az role assignment list --scope "$scope" --query "[?principalId=='$principal' && roleDefinitionName=='Storage Blob Data Contributor'] | length(@)" -o tsv) == 0 ]];then
 az role assignment create --scope "$scope" --assignee-object-id "$principal" --assignee-principal-type ServicePrincipal --role 'Storage Blob Data Contributor' -o none
fi
az containerapp create -g "$group" -n "$name" --environment "$env" --image "$image" \
 --user-assigned "$identity" "$pull" --registry-identity "$pull" --registry-server "$server" \
 --command python --args backend/gateway.py --env-vars METER_ACCOUNT="$meter" METER_CLIENT_ID="$client" \
 --ingress external --target-port 8765 --transport http --cpu 1 --memory 2Gi --min-replicas 0 --max-replicas 1 -o none
echo 'Waiting for the gateway to reject an unauthenticated request.'
for i in {1..15}; do
 status=$(curl -sS --max-time 12 -X POST "https://$name.$domain/convert/doc" -o /dev/null -w '%{http_code}' || true)
 if [[ $status == 403 ]];then
  echo 'Gateway requires service identity. Allow for role propagation before testing Vercel.'
  exit 0
 fi
 if [[ $status == 2* ]];then az containerapp ingress disable -g "$group" -n "$name" -o none; break; fi
 sleep 5
done
echo 'Gateway authorization check incomplete.' >&2
exit 1
