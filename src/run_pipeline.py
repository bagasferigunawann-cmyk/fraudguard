"""
FraudGuard - Step 4: End-to-End Pipeline Orchestrator
Menjalankan seluruh tahapan pipeline (Extract/Generate -> Medallion Transform & DQ -> ML Fraud Scoring)
dengan logging terstruktur dan pengukuran durasi tiap tahap.
"""

import logging
import sys
import time
from pathlib import Path

# Pastikan folder src bisa di-import saat dijalankan dari root maupun dari dalam src
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from generate_data import main as run_generate_data
from transform_duckdb import run_medallion_pipeline
from score_fraud import run_fraud_scoring


LOG_DIR = SRC_DIR.parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOG_DIR / "pipeline.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("fraudguard.pipeline")


def run_step(step_name: str, func) -> None:
    logger.info("START  | %s", step_name)
    start = time.perf_counter()
    try:
        func()
        elapsed = time.perf_counter() - start
        logger.info("DONE   | %s (%.2fs)", step_name, elapsed)
    except Exception as exc:
        elapsed = time.perf_counter() - start
        logger.error("FAILED | %s setelah %.2fs -> %s", step_name, elapsed, exc)
        raise


def main() -> None:
    total_start = time.perf_counter()
    logger.info("========================================")
    logger.info("FraudGuard End-to-End Pipeline Started")
    logger.info("========================================")

    run_step("Step 1: Generate Synthetic Transactions (Parquet)", run_generate_data)
    run_step("Step 2: DuckDB Medallion Transform & Data Quality", run_medallion_pipeline)
    run_step("Step 3: ML Anomaly Detection & Fraud Scoring", run_fraud_scoring)

    total_elapsed = time.perf_counter() - total_start
    logger.info("========================================")
    logger.info("Pipeline selesai dengan sukses dalam %.2fs", total_elapsed)
    logger.info("========================================")


if __name__ == "__main__":
    main()
