# Phase 2 — IBM Cloud Setup Guide

## What You Need to Fill In

Open the file `FundWise-AI/.env` in Notepad or VS Code and replace the placeholder values below.

---

## Credential 1 — IBM Cloud API Key

**Where to get it:**
1. Go to https://cloud.ibm.com/iam/apikeys
2. Click "Create an IBM Cloud API key"
3. Name: `fundwise-ai-key`
4. Click Create → immediately Copy the key

**What to put in .env:**
```
IBM_WATSONX_API_KEY=paste_your_api_key_here
```

---

## Credential 2 — watsonx.ai Project ID

**You already have this** — it was visible in your browser URL when you created the FundWise-AI project:

```
IBM_WATSONX_PROJECT_ID=40b54c08-070e-44d6-a876-ee566e4ee558
```

This is already correct in your `.env` file — no change needed.

---

## Credential 3 — IBM Cloudant URL and API Key

**Where to get it:**
1. Go to https://cloud.ibm.com/resources
2. Under "Databases" → click `fundwise-cloudant`
3. In the left sidebar → click "Service credentials"
4. Click "New credential +" → Name: `fundwise-cloudant-creds` → Role: Manager → Add
5. Click the chevron (›) to expand the credential
6. Find these two values in the JSON:

```json
{
  "apikey": "COPY_THIS_VALUE",
  "url": "COPY_THIS_VALUE"
}
```

**What to put in .env:**
```
CLOUDANT_URL=https://your-instance.cloudantnosqldb.appdomain.cloud
CLOUDANT_API_KEY=paste_your_cloudant_apikey_here
```

---

## Credential 4 — JWT Secret Key

**Generate it by running this command in PowerShell:**
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the output (a long random string) and paste it:
```
JWT_SECRET_KEY=paste_the_generated_string_here
```

---

## Credential 5 — IBM Cloud Object Storage (Optional for now)

Object Storage was auto-created when you created the watsonx.ai project. We will set up the COS credentials in Phase 4 when we actually need to upload documents. You can leave the COS fields as placeholders for now.

---

## After Filling In .env — Run the Connection Test

```powershell
cd C:\Users\JATIN\OneDrive\Desktop\FundWise-AI\backend
python test_connections.py
```

Expected output:
```
[OK] .env file loaded
[OK] IBM watsonx.ai Runtime — connected
[OK] IBM Cloudant — connected
[SKIP] IBM Cloud Object Storage — skipped (optional for now)
[OK] ChromaDB — local instance ready
```

---

## Phase 2 Checklist

- [ ] IBM Cloud API key created and added to .env
- [ ] watsonx.ai Project ID confirmed in .env
- [ ] Cloudant service credentials created and added to .env
- [ ] JWT secret key generated and added to .env
- [ ] `python test_connections.py` runs with no [FAIL] results
- [ ] .env file is NOT committed to Git (verify: `git status` should not show .env)
