from pathlib import Path

import pytest
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from nsw_property import parser

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "001_SALES_DATA_NNME_23112026.DAT"


@pytest.fixture(scope="session")
def spark():
    session = SparkSession.builder.master("local[1]").appName("tests").getOrCreate()
    yield session
    session.stop()


@pytest.fixture(scope="session")
def records(spark):
    raw = spark.read.text(str(FIXTURE)).withColumn("_source_file", F.lit(FIXTURE.name))
    return parser.split_records(raw)


def records(spark):
    raw = (
        spark.read.text(str(FIXTURE))
        .withColumn("_source_file", F.lit(FIXTURE.name))
    )
    return parser.split_records(raw)


def test_file_reconciles_with_footer(records):
    row = parser.reconcile(records).collect()[0]
    assert row.is_complete
    assert row.expected_b == 23


def test_one_row_per_sale(records):
    sales = parser.build_sales(records)
    assert sales.count() == 23
    assert sales.select("property_id", "dealing_number").distinct().count() == 23


def test_known_sale_is_parsed_correctly(records):
    sale = parser.build_sales(records).where("property_id = 6592").collect()[0]
    assert sale.suburb == "CESSNOCK"
    assert sale.purchase_price == 660000
    assert str(sale.contract_date) == "2026-10-06"
    assert sale.area_sqm == pytest.approx(834.7)
    assert sale.purchaser_count == 1
    assert sale.vendor_count == 4
    assert sale.legal_description == "9/E/5380"


def test_hectares_converted_to_sqm(records):
    sale = parser.parse_sales(records).where("area_type = 'H'").collect()[0]
    assert sale.area_sqm == pytest.approx(sale.area * 10000)


def test_all_sales_pass_quality_checks(records):
    sales = parser.add_quality_flags(parser.build_sales(records))
    assert sales.where("NOT is_valid").count() == 0


def test_strata_lot_number_is_parsed(records):
    columns = parser.parse_sales(records).columns
    assert "strata_lot_number" in columns
