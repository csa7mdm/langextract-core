$ErrorActionPreference = "Stop"
gcloud run deploy langextract-core-api `
  --source $PSScriptRoot `
  --region us-central1 `
  --project mizan-cloud `
  --allow-unauthenticated `
  --min-instances 0 `
  --max-instances 1 `
  --memory 256Mi
