# S3 Upload Notes

## Goal
Upload the local Parquet data lake to S3 so the raw tick archive no longer has to live only on the laptop.

## Current local source
- `data_lake/fx_ticks`

## Recommended first upload
- Upload the current 6-month dataset first
- Confirm bucket layout and access
- Only then expand to later batches

## Expected S3 layout
- `s3://<bucket>/frictiongraph/data_lake/fx_ticks/...`

The local partition layout is already suitable for object storage:
- `dataset=...`
- `instrument=...`
- `year=...`
- `month=...`
- `date=...`

## One-time setup
1. Create an AWS account if you do not already have one
2. Create an S3 bucket
3. Install AWS CLI
4. Run `aws configure` or set up an AWS profile
5. Copy `config/aws_s3_config.example.env` to `.env.s3`
6. Fill in:
   - `AWS_PROFILE`
   - `AWS_REGION`
   - `S3_BUCKET`
   - `S3_PREFIX`
   - `LOCAL_DATA_LAKE`

## Upload command
```bash
bash scripts/upload_parquet_to_s3.sh
```

## Notes
- This script only uploads `*.parquet`
- It keeps the local directory structure intact on S3
- It does not delete local files
- It does not delete remote files

## After upload
Possible next steps:
- keep local Parquet as a working cache
- archive older local batches after verifying S3
- later add Athena or another query layer on top of the bucket
