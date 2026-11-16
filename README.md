# Enterprise Documentation Q&A Assistant — AWS Edition

[![Deploy to AWS EC2](https://github.com/karangy7904/Enterprise-docs-assistant-AWS/actions/workflows/deploy.yml/badge.svg)](https://github.com/karangy7904/Enterprise-docs-assistant-AWS/actions/workflows/deploy.yml)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-AWS%20EC2-orange?style=flat&logo=amazon-aws)](http://32.236.81.253)
[![Evaluation Report](https://img.shields.io/badge/Evaluation-Report-green?style=flat&logo=markdown)](./EVALUATION_REPORT.md)
[![Recall@6](https://img.shields.io/badge/Recall%406-100%25-brightgreen)](./evaluation/retrieval_metrics.json)
[![MRR](https://img.shields.io/badge/MRR-0.858-blue)](./evaluation/retrieval_metrics.json)

A complete production-ready prototype developed for the **HCLTech Future Ready AI Engineer Hackathon**. It features a modern Gradio web interface, FastAPI REST endpoints, multi-format document ingestion, Amazon S3 raw archive, Amazon Bedrock embeddings (`amazon.titan-embed-text-v2:0`), Amazon OpenSearch Serverless (AOSS) vector retrieval, LangGraph agentic RAG orchestration with citation validation, session isolation, automated CI/CD to AWS EC2, and a comprehensive evaluation benchmark.

- **Live EC2 Deployment:** [http://32.236.81.253](http://32.236.81.253) (or HTTPS [https://32.236.81.253](https://32.236.81.253))
- **Detailed Evaluation Report:** See [EVALUATION_REPORT.md](./EVALUATION_REPORT.md) for full benchmark results (Recall@6 = 100%, MRR = 0.858), latency measurements, and the 5 demonstration case studies.
- **Session-Isolated Architecture:** Each user session maintains private vector indexes (`metadata.session_id`) with automatic ephemeral teardown upon session exit.

> **Knowledge-source boundary:** the hackathon brief limits the assistant's knowledge collection to supplied PDF, HTML, Markdown and TXT documents and their permitted content. The external URL/RSS/API/sitemap connectors in this project are for sources you are explicitly authorized to collect and use. Do not crawl private, authenticated, restricted, or disallowed sites. Respect each source's terms, robots rules, rate limits and copyright.

## 1. Architecture

```text
                         ┌───────────────────────────────┐
                         │ Gradio UI (port 8000)         │
                         │ Upload | External Sources | QA │
                         └──────────────┬────────────────┘
                                        │
                         ┌──────────────▼────────────────┐
                         │ FastAPI                       │
                         │ /ask /ingest/file /ingest/url │
                         └──────────┬───────────┬────────┘
                                    │           │
                       INGESTION    │           │   QUESTION / RAG
                                    │           │
  Local PDF/HTML/MD/TXT ─┐          │           ▼
  Public web page ───────┤    ┌─────▼─────┐  ┌──────────────────────┐
  PDF URL ───────────────┤───►│ Fetch and │  │ LangGraph RAG        │
  RSS / Atom ────────────┤    │ normalize │  │ retrieve → assess   │
  Sitemap ───────────────┤    └─────┬─────┘  │ → generate/fallback │
  JSON REST API ─────────┘          │        └──────────┬───────────┘
                                    ▼                   │
                              Amazon S3                 │
                              raw documents             │
                                    │                   │
                                    ▼                   ▼
                         Parse → clean → chunk   Bedrock Chat Model
                                    │                   ▲
                                    ▼                   │
                          Bedrock Titan Embeddings ─────┤
                                    │                   │
                                    ▼                   │
                       OpenSearch Serverless ◄──────────┘
                         vector index / top-k
                                    │
                                    ▼
                         Answer + verified chunk IDs
                         + source URLs + excerpts
```

### Components

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | Gradio | Upload documents, add external source URLs, ask questions, view citations |
| API | FastAPI | REST endpoints for ingestion and Q&A |
| External collection | Requests, BeautifulSoup, feedparser | HTML, PDF, RSS, sitemap and JSON API collection |
| Object storage | Amazon S3 | Raw source payloads |
| Parsing/chunking | pypdf, BeautifulSoup, LangChain text splitter | Extract and split searchable text |
| Embeddings | Amazon Bedrock Titan Text Embeddings V2 | Convert chunks and questions into vectors |
| Vector database | Amazon OpenSearch Serverless | Store vectors and retrieve relevant chunks |
| LLM | Amazon Bedrock Nova Pro (`amazon.nova-pro-v1:0`) | Generate evidence-grounded answers with advanced reasoning |
| Orchestration | LangGraph | Retrieval, evidence threshold, generation and fallback |
| Tool interface | MCP | Expose knowledge-base search as a tool |

## 2. Prerequisites

- An AWS account with billing enabled. AWS services used here may incur charges.
- Python 3.11 (recommended) and Git.
- AWS CLI v2.
- Access to Amazon Bedrock models in the selected AWS region.
- Permission to create/use an S3 bucket and an OpenSearch Serverless collection.

Check versions:

```bash
python --version
aws --version
```

## 3. Download, extract and open the project

Download the ZIP from the ChatGPT message, extract it, and open the extracted `enterprise-docs-assistant-aws` folder in VS Code.

```bash
cd enterprise-docs-assistant-aws
```

All setup, configuration and run instructions are in this README. The only Markdown file in the project is this one.

## 4. Create AWS credentials for local development

For a personal prototype, create an IAM identity dedicated to this project. Prefer temporary credentials/roles where available. Do not use root-account access keys.

Configure the AWS CLI:

```bash
aws configure
```

Enter the access key, secret key, default region (for example `ap-south-1`) and output format `json`.

Verify authentication:

```bash
aws sts get-caller-identity
```

If this command fails, fix AWS credentials/permissions before proceeding. Never paste access keys into source code, `.env`, screenshots, chat, or GitHub. The AWS SDK uses the standard credential chain, so `boto3` automatically reads credentials from the CLI profile or an attached IAM role.

### IAM permissions

The IAM identity used by the application needs, at minimum, permissions appropriate to:

- S3: `s3:PutObject` for the selected bucket/prefix (and `s3:ListBucket` if you add listing features).
- Bedrock: `bedrock:InvokeModel` for the selected chat and embedding model IDs.
- OpenSearch Serverless: data access to the collection/index, plus the required AWS permissions to discover/use the collection. The collection's **data access policy** must also grant the IAM principal index read/write permissions.

For setup, an administrator may need to create the OpenSearch collection and its encryption, network and data access policies. Avoid broad `*` permissions in a real deployment; scope policies to the project bucket, model ARNs and collection.

## 5. Enable Bedrock model access

1. Open the AWS Console and select your chosen region (keep it the same for Bedrock, S3 and OpenSearch where practical).
2. Open **Amazon Bedrock → Model access** (the console wording may vary by region/account).
3. Request/enable access to a text-generation model supported in that region, such as Amazon Nova Lite.
4. Confirm access to **Amazon Titan Text Embeddings V2**.
5. Check the model IDs and region availability in the Bedrock console before using them. Model availability and access requirements can change.

Default IDs in `.env.example`:

```env
BEDROCK_CHAT_MODEL_ID=amazon.nova-pro-v1:0
BEDROCK_EMBED_MODEL_ID=amazon.titan-embed-text-v2:0
```

If you select another model, change its exact model ID in `.env`. Do not assume every model is available in every region.

## 6. Create an S3 bucket

Choose a globally unique bucket name. Example below uses a placeholder; replace it before running.

**PowerShell:**

```powershell
$env:AWS_REGION="ap-south-1"
$env:BUCKET="your-unique-enterprise-docs-bucket"
aws s3api create-bucket --bucket $env:BUCKET --region $env:AWS_REGION --create-bucket-configuration LocationConstraint=$env:AWS_REGION
aws s3api put-public-access-block --bucket $env:BUCKET --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
```

For `us-east-1`, omit `--create-bucket-configuration`:

```bash
aws s3api create-bucket --bucket your-unique-enterprise-docs-bucket --region us-east-1
```

Keep the bucket private. The application uploads original source payloads under the `raw/` prefix. S3 versioning and lifecycle rules are sensible additions for a longer-running deployment.

## 7. Create OpenSearch Serverless vector collection

This project uses **Amazon OpenSearch Serverless (AOSS)** with the AWS SigV4 service name `aoss`.

In AWS Console:

1. Open **Amazon OpenSearch Service → Serverless → Collections → Create collection**.
2. Name it `enterprise-docs-vectors` (or another name).
3. Select **Vector search** as the collection type.
4. Select the same region used in `.env`.
5. Configure encryption. For a hackathon prototype, the AWS-managed key option is the simplest.
6. Configure network access. For local development, choose an appropriate public endpoint policy only if permitted by your security requirements. A public network policy does not make the collection data public by itself; IAM/SigV4 and the data access policy are still required. Prefer private access for production.
7. Create a **data access policy** granting your IAM user/role permissions to create indexes and read/write documents in this collection. The principal must be the IAM ARN used by `aws sts get-caller-identity` (or the role ARN used by the deployed app).
8. Wait until the collection is active, then copy its **collection endpoint**.

The data access policy must allow the app principal the equivalent of:

- `aoss:CreateIndex`, `aoss:UpdateIndex`, `aoss:DescribeIndex`
- `aoss:ReadDocument`, `aoss:WriteDocument`

The exact policy JSON and resource patterns depend on the collection name and AWS console policy editor. Do not skip the data access policy: IAM permissions alone are not sufficient for AOSS data-plane access.

Set `OPENSEARCH_URL` to the collection endpoint, including `https://` and without a trailing slash. Example shape only:

```env
OPENSEARCH_URL=https://collection-id.region.aoss.amazonaws.com
```

## 8. Configure the project

Create your local environment file.

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**macOS/Linux:**

```bash
cp .env.example .env
```

Open `.env` and update these values:

```env
AWS_REGION=ap-south-1
S3_BUCKET=your-unique-enterprise-docs-bucket
S3_RAW_PREFIX=raw
BEDROCK_CHAT_MODEL_ID=amazon.nova-pro-v1:0
BEDROCK_EMBED_MODEL_ID=amazon.titan-embed-text-v2:0
OPENSEARCH_URL=https://YOUR-COLLECTION-ENDPOINT.ap-south-1.aoss.amazonaws.com
OPENSEARCH_INDEX=enterprise-docs
OPENSEARCH_SERVICE=aoss
EMBEDDING_DIMENSION=1024
TOP_K=6
MIN_RELEVANCE_SCORE=0.25
CHUNK_SIZE=1000
CHUNK_OVERLAP=150
```

Keep `EMBEDDING_DIMENSION=1024` for the default Titan Text Embeddings V2 configuration. If you change the embedding model or output dimensions, update the index dimension to match and recreate the index if it already exists.

## 9. Install Python dependencies

**Windows PowerShell:**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, run this in the current terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 10. Create the vector index

After `.env`, AWS credentials, Bedrock access and the AOSS collection/policies are ready:

```bash
python -m app.pipeline.setup_opensearch
```

Expected result:

```text
OpenSearch index is ready
```

If you see `403`, check both IAM permissions and the OpenSearch Serverless data access policy. If you see a connection timeout, check the collection endpoint and network policy. If you see a model access error, check Bedrock model access and region.

## 11. Run the complete application (Gradio + FastAPI)

From the project root, with the virtual environment activated:

```bash
python -m app.main
```

Open:

- Gradio web app: http://127.0.0.1:8000
- FastAPI Swagger docs: http://127.0.0.1:8000/docs
- Health endpoint: http://127.0.0.1:8000/health

The Gradio app has three tabs:

1. **Ask:** ask questions and see the answer plus cited source excerpts.
2. **Upload documents:** upload PDF, TXT, Markdown or HTML files. The app extracts text, stores the raw file in S3 and indexes chunks in OpenSearch.
3. **External sources:** collect an authorized web page, PDF URL, RSS/Atom feed, sitemap or JSON REST endpoint; raw payloads are stored in S3 and extracted text is indexed.

Stop the server with `Ctrl+C`.

## 12. Ingest sources from the command line

### A. Ingest local documents

```bash
python -m app.pipeline.run --local ./documents/handbook.pdf ./documents/faq.md ./documents/policy.txt
```

Supported extensions: `.pdf`, `.txt`, `.md`, `.markdown`, `.html`, `.htm`.

### B. Ingest URLs from `config/sources.json`

Edit `config/sources.json`. Example:

```json
{
  "sources": [
    {"type": "web", "url": "https://docs.example.com/allowed-page", "tags": ["product-docs"]},
    {"type": "pdf", "url": "https://docs.example.com/manual.pdf", "tags": ["manual"]},
    {"type": "rss", "url": "https://docs.example.com/feed.xml", "tags": ["release-notes"]},
    {"type": "sitemap", "url": "https://docs.example.com/sitemap.xml", "tags": ["documentation"]},
    {"type": "api", "url": "https://api.example.com/public/docs", "text_fields": ["title", "body", "updated_at"], "id_field": "id", "tags": ["public-api"]}
  ]
}
```

Then run:

```bash
python -m app.pipeline.run --config config/sources.json
```

Connector behaviour:

- `web`: downloads an HTML page and extracts its main/article/body text.
- `pdf`: downloads a PDF and extracts its text.
- `rss`: reads feed entries and fetches linked pages.
- `sitemap`: discovers a bounded number of URLs and fetches each page.
- `api`: reads a JSON GET endpoint. By default, records are expected to be a JSON list or an object containing `items` or `results`. `text_fields` controls which record fields are indexed; `id_field` provides record identity.

The current API connector is for public/read-only GET endpoints. It does not handle OAuth login, API pagination, POST requests, JavaScript-rendered sites or authenticated enterprise portals. Add an approved connector for those cases rather than storing credentials in source files.

## 13. REST API examples

### Ask a question

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"What is the account access procedure?"}'
```

### Ingest an external page

```bash
curl -X POST http://127.0.0.1:8000/ingest/url \
  -H "Content-Type: application/json" \
  -d '{"url":"https://docs.example.com/allowed-page","kind":"web","tags":["approved-docs"]}'
```

### Upload a file

```bash
curl -X POST http://127.0.0.1:8000/ingest/file \
  -F "file=@./documents/handbook.pdf"
```

## 14. MCP search tool

The project exposes the indexed knowledge search as an MCP tool. In a second terminal, activate the same virtual environment and run:

```bash
python -m app.mcp.server
```

The tool is named `search_knowledge_base(query, top_k)`. This is a stdio MCP server; connect it to an MCP-compatible client using that client's documented stdio configuration. MCP is a tool interface around retrieval, not a replacement for the vector database or the RAG pipeline.

## 15. Evaluation

The starter test set is in `evaluation/questions.json`. It includes sample answerable and unanswerable questions. These are placeholders: they are not evidence labels until you review your actual ingested corpus.

1. Ingest the approved documentation collection.
2. Run retrieval for each question and inspect the returned chunk IDs and excerpts.
3. Fill `relevant_chunk_ids` in `evaluation/questions.json` with manually judged relevant chunk IDs.
4. Run:

```bash
python -m evaluation.evaluate
```

The script reports Recall@K and Mean Reciprocal Rank (MRR) for labelled questions. For questions without labels, it prints retrieved results so you can annotate them.

For the hackathon evaluation report, also manually score answer groundedness, citation correctness, usefulness, conflict visibility and fallback behaviour. Include the test-set size, label-creation method, failures and limitations. Do not report a metric as measured until you have run it against your own indexed corpus and labels.

## 16. Run with Docker (optional)

After `.env` and AWS resources are configured:

```bash
docker build -t enterprise-docs-assistant .
docker run --rm -p 8000:8000 --env-file .env enterprise-docs-assistant
```

The container needs AWS credentials. For local testing, you can mount your AWS shared credentials directory, or pass a suitable profile configuration. For AWS deployment, use an ECS task role rather than baking access keys into the image.

## 17. AWS deployment path (after local validation)

For a hackathon prototype, first run locally and validate retrieval. A sensible AWS-hosted next step is:

- Build the Docker image and push it to Amazon ECR.
- Run the container on Amazon ECS Fargate behind an Application Load Balancer.
- Attach an ECS task IAM role with scoped S3, Bedrock and OpenSearch permissions.
- Keep S3 and OpenSearch private where practical; configure VPC connectivity/network policies.
- Store secrets in AWS Secrets Manager or Parameter Store if any external connector needs credentials.
- Use CloudWatch Logs and metrics.
- For scheduled ingestion, run a separate ECS task from EventBridge Scheduler. For resilient high-volume ingestion, add SQS, retries/DLQ and a persistent source-change registry (e.g. DynamoDB).

These deployment resources are not provisioned automatically by this repository. The delivered code is a local-running prototype that connects to real AWS services once the account resources and permissions are configured.

## 18. Troubleshooting

| Error | What to check |
|---|---|
| `Unable to locate credentials` | Run `aws configure`; verify with `aws sts get-caller-identity`; check active profile |
| Bedrock `AccessDeniedException` | Model access, region, model ID and `bedrock:InvokeModel` permission |
| Bedrock model not found | Exact model ID and region availability |
| S3 `AccessDenied` | Bucket name, region, bucket policy and `s3:PutObject` permission |
| OpenSearch `403` | AOSS data access policy principal and index permissions, plus IAM permissions |
| OpenSearch timeout | Correct collection endpoint and network policy |
| Vector dimension error | Embedding output dimension must match `EMBEDDING_DIMENSION` and index mapping |
| No answer / not found | Confirm documents were indexed, inspect retrieval results, lower/retune threshold only after evaluation |
| Empty PDF extraction | PDF may be scanned/image-only; OCR or a multimodal page extraction stage is required |

## 19. Important limitations and honest demo notes

- This is a hackathon/learning prototype, not a production-secure enterprise service.
- External connectors are intentionally basic: no browser automation, authentication, API pagination, robust robots.txt parser, distributed rate limiting or scheduled change detection.
- Current PDF ingestion extracts embedded text. Scanned PDFs, screenshots, diagrams and charts need OCR/vision extraction; do not claim those are fully supported by this version.
- Chunk IDs are deterministic for a source URL and chunk position. Re-ingesting changed content can leave stale extra chunks if the new document has fewer chunks. A production pipeline should track source versions and delete/replace old chunks atomically.
- Conflict handling is prompt-guided: the LLM is instructed to surface disagreements in retrieved evidence. It is not a separately validated contradiction-detection model. Evaluate it with deliberately conflicting documents.
- Citation validation checks that the answer includes IDs corresponding to retrieved chunks. It does not prove that every statement is entailed by the cited passage; manually evaluate faithfulness.
- The retrieval relevance threshold is a starting value and must be calibrated on your own corpus. OpenSearch similarity scores are not universal confidence probabilities.
- Evaluation relevance labels must be created and reviewed by you; the included questions are starter examples only.
- No AWS resource is created and no AWS charge is incurred until you configure and run the project against your own account. AWS service use can incur charges once enabled.

## 20. Suggested live demo sequence

1. Show the architecture and explain the ingestion path.
2. Upload one supplied PDF/FAQ and one permitted HTML/Markdown document.
3. Show raw files arriving in the private S3 bucket.
4. Show indexed vectors in the OpenSearch collection.
5. Ask a direct question and show the source citation/excerpt.
6. Ask the same question with different wording to demonstrate semantic retrieval.
7. Add two approved documents that disagree and ask a version-sensitive question; show the disagreement instead of hiding it.
8. Ask an unsupported question and demonstrate the fallback response.
9. Show the labelled evaluation set and report only metrics you actually measured.

---

**Project start command:**

```bash
python -m app.main
```
