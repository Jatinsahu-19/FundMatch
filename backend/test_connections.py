"""
FundWise AI — IBM Cloud Connection Test Script
Run this AFTER filling in your .env file to verify all services are reachable.

Usage:
    cd backend
    python test_connections.py

Expected output when everything is configured correctly:
    [OK] .env file loaded
    [OK] IBM watsonx.ai Runtime — reachable
    [OK] IBM Cloudant — reachable
    [--] IBM Cloud Object Storage — skipped (COS_API_KEY not set)
    [OK] ChromaDB — local instance ready

If you see [FAIL] for any service, check that the credential in .env is correct.
"""

import os
import sys

# Load .env file
from pathlib import Path
env_path = Path(__file__).parent.parent / ".env"
if not env_path.exists():
    print("[FAIL] .env file not found. Run: Copy-Item .env.example .env")
    sys.exit(1)

# Load env vars manually (avoid requiring dotenv at this stage)
with open(env_path) as f:
    for line in f:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

print("[OK] .env file loaded\n")

# ── Test 1: IBM watsonx.ai Runtime ───────────────────────────────────────────
print("Testing IBM watsonx.ai Runtime...")
api_key = os.environ.get("IBM_WATSONX_API_KEY", "")
project_id = os.environ.get("IBM_WATSONX_PROJECT_ID", "")
url = os.environ.get("IBM_WATSONX_URL", "")

if not api_key or api_key == "your_ibm_cloud_api_key_here":
    print("[SKIP] IBM_WATSONX_API_KEY not set in .env — fill this in first\n")
else:
    try:
        from ibm_watsonx_ai import APIClient, Credentials
        credentials = Credentials(url=url, api_key=api_key)
        client = APIClient(credentials=credentials, project_id=project_id)
        models = client.foundation_models.TextModels
        print(f"[OK]  IBM watsonx.ai Runtime — connected (project: {project_id[:8]}...)\n")
    except Exception as e:
        print(f"[FAIL] IBM watsonx.ai Runtime — {e}\n")

# ── Test 2: IBM Cloudant ──────────────────────────────────────────────────────
print("Testing IBM Cloudant...")
cloudant_url = os.environ.get("CLOUDANT_URL", "")
cloudant_key = os.environ.get("CLOUDANT_API_KEY", "")

if not cloudant_key or cloudant_key == "your_cloudant_api_key_here":
    print("[SKIP] CLOUDANT_API_KEY not set in .env — fill this in first\n")
else:
    try:
        from ibmcloudant.cloudant_v1 import CloudantV1
        from ibm_cloud_sdk_core.authenticators import IAMAuthenticator
        authenticator = IAMAuthenticator(cloudant_key)
        service = CloudantV1(authenticator=authenticator)
        service.set_service_url(cloudant_url)
        response = service.get_server_information().get_result()
        print(f"[OK]  IBM Cloudant — connected (version: {response.get('version', 'unknown')})\n")
    except Exception as e:
        print(f"[FAIL] IBM Cloudant — {e}\n")

# ── Test 3: IBM Cloud Object Storage ─────────────────────────────────────────
print("Testing IBM Cloud Object Storage...")
cos_key = os.environ.get("COS_API_KEY", "")
cos_crn = os.environ.get("COS_INSTANCE_CRN", "")
cos_endpoint = os.environ.get("COS_ENDPOINT", "")
cos_bucket = os.environ.get("COS_BUCKET_NAME", "fundwise-documents")

if not cos_key or cos_key == "your_cos_api_key_here":
    print("[SKIP] COS_API_KEY not set in .env — Object Storage setup is optional for now\n")
else:
    try:
        import ibm_boto3
        from ibm_botocore.client import Config
        cos_client = ibm_boto3.client(
            "s3",
            ibm_api_key_id=cos_key,
            ibm_service_instance_id=cos_crn,
            config=Config(signature_version="oauth"),
            endpoint_url=cos_endpoint,
        )
        buckets = cos_client.list_buckets()
        print(f"[OK]  IBM Cloud Object Storage — connected\n")
    except Exception as e:
        print(f"[FAIL] IBM Cloud Object Storage — {e}\n")

# ── Test 4: ChromaDB ──────────────────────────────────────────────────────────
print("Testing ChromaDB (local)...")
chroma_dir = os.environ.get("CHROMA_PERSIST_DIRECTORY", "./chroma_db")
try:
    import chromadb
    client = chromadb.PersistentClient(path=chroma_dir)
    collections = client.list_collections()
    print(f"[OK]  ChromaDB — local instance ready (path: {chroma_dir})\n")
except Exception as e:
    print(f"[FAIL] ChromaDB — {e}\n")

print("=" * 50)
print("Connection test complete.")
print("Fix any [FAIL] items above before proceeding to Phase 3.")
