"""Apache Beam batch ETL pipeline (runs locally on DirectRunner or on DataflowRunner).

Example local run:
    python -m src.pipelines.batch_pipeline \
        --input data/fixtures/sample_train_FD001.txt \
        --output-prefix /tmp/cmapss_out
"""

from __future__ import annotations

import argparse
import json

from src.pipelines.transforms import parse_cmapss_line, to_silver_record


def run(argv: list[str] | None = None) -> None:
    import apache_beam as beam
    from apache_beam.options.pipeline_options import PipelineOptions

    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Local or gs:// path to raw FD001 file.")
    parser.add_argument("--output-prefix", default=None, help="Local/GCS prefix for JSONL outputs.")
    parser.add_argument("--bq-bronze-table", default=None, help="PROJECT:DATASET.TABLE")
    parser.add_argument("--bq-silver-table", default=None, help="PROJECT:DATASET.TABLE")
    parser.add_argument("--bq-error-table", default=None, help="PROJECT:DATASET.TABLE")
    known_args, pipeline_args = parser.parse_known_args(argv)

    options = PipelineOptions(pipeline_args)
    source_name = known_args.input.split("/")[-1]

    class ParseAndValidate(beam.DoFn):
        VALID_TAG = "valid"
        ERROR_TAG = "error"

        def process(self, line: str):
            valid, err = parse_cmapss_line(line, source_file=source_name)
            if valid is not None:
                yield beam.pvalue.TaggedOutput(self.VALID_TAG, valid)
            elif err is not None:
                yield beam.pvalue.TaggedOutput(self.ERROR_TAG, err)

    with beam.Pipeline(options=options) as p:
        results = (
            p
            | "ReadRawLines" >> beam.io.ReadFromText(known_args.input)
            | "ParseAndValidate" >> beam.ParDo(ParseAndValidate()).with_outputs(
                ParseAndValidate.VALID_TAG,
                ParseAndValidate.ERROR_TAG,
            )
        )

        valid_bronze = results[ParseAndValidate.VALID_TAG]
        errors = results[ParseAndValidate.ERROR_TAG]
        silver = valid_bronze | "ProjectToSilver" >> beam.Map(to_silver_record)

        if known_args.bq_bronze_table:
            valid_bronze | "WriteBronzeBQ" >> beam.io.WriteToBigQuery(
                known_args.bq_bronze_table,
                write_disposition=beam.io.BigQueryDisposition.WRITE_APPEND,
                create_disposition=beam.io.BigQueryDisposition.CREATE_NEVER,
            )
        if known_args.bq_silver_table:
            silver | "WriteSilverBQ" >> beam.io.WriteToBigQuery(
                known_args.bq_silver_table,
                write_disposition=beam.io.BigQueryDisposition.WRITE_APPEND,
                create_disposition=beam.io.BigQueryDisposition.CREATE_NEVER,
            )
        if known_args.bq_error_table:
            errors | "WriteErrorsBQ" >> beam.io.WriteToBigQuery(
                known_args.bq_error_table,
                write_disposition=beam.io.BigQueryDisposition.WRITE_APPEND,
                create_disposition=beam.io.BigQueryDisposition.CREATE_NEVER,
            )

        if known_args.output_prefix:
            (
                valid_bronze
                | "BronzeToJson" >> beam.Map(json.dumps)
                | "WriteBronzeLocal" >> beam.io.WriteToText(f"{known_args.output_prefix}/bronze", file_name_suffix=".jsonl")
            )
            (
                silver
                | "SilverToJson" >> beam.Map(json.dumps)
                | "WriteSilverLocal" >> beam.io.WriteToText(f"{known_args.output_prefix}/silver", file_name_suffix=".jsonl")
            )
            (
                errors
                | "ErrorToJson" >> beam.Map(json.dumps)
                | "WriteErrorsLocal" >> beam.io.WriteToText(f"{known_args.output_prefix}/errors", file_name_suffix=".jsonl")
            )


if __name__ == "__main__":
    run()
