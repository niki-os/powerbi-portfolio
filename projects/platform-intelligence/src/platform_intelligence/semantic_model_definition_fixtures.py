"""Fictional semantic model definition fixtures using documented TMDL and TMSL structures."""

from __future__ import annotations

import base64
import json

SENTINEL = "KINFIELD-MODEL-SENTINEL-4e1c"


def _b64(payload) -> str:
    if isinstance(payload, (dict, list)):
        raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    elif isinstance(payload, str):
        raw = payload.encode("utf-8")
    else:
        raw = payload
    return base64.b64encode(raw).decode("ascii")


def _part(path: str, payload) -> dict:
    return {"path": path, "payload": _b64(payload), "payloadType": "InlineBase64"}


def tmdl_definition(model_name: str, *, changed: bool = False, malformed: bool = False, unsafe: bool = False) -> dict:
    revenue = "SUM(Sales[Amount])" if not changed else "SUM(Sales[Amount]) + 0"
    sales = f"""/// Fictional sales facts
table Sales

	/// Fictional revenue
	measure Revenue = {revenue}
		formatString: $#,##0.00
		displayFolder: Sales
		annotation Sentinel = {SENTINEL}

	measure Cost = SUM(Sales[Amount]) * 0.6
		formatString: $#,##0.00
		displayFolder: Sales

	measure 'Gross Profit' = [Revenue] - [Cost]
		formatString: $#,##0.00
		displayFolder: Sales

	measure 'Gross Margin' = DIVIDE([Gross Profit], [Revenue])
		formatString: 0.00%
		formatStringDefinition = "0.00%"

	measure 'Order Count' = DISTINCTCOUNT(Sales[OrderId])
		formatString: #,##0

	measure 'Prior Period Revenue' = CALCULATE([Revenue], DATEADD(Sales[OrderDate], -1, MONTH))
		formatString: $#,##0.00

	column OrderId
		dataType: int64
		isHidden
		summarizeBy: none
		sourceColumn: OrderId

	column Amount
		dataType: double
		formatString: $#,##0.00
		summarizeBy: sum
		sourceColumn: Amount

	column Region
		dataType: string
		summarizeBy: none
		sourceColumn: Region

	column OrderDate
		dataType: dateTime
		formatString: yyyy-mm-dd
		summarizeBy: none
		sourceColumn: OrderDate

	column ShipDate
		dataType: dateTime
		formatString: yyyy-mm-dd
		summarizeBy: none
		sourceColumn: ShipDate

	column ProductKey
		dataType: int64
		isHidden
		summarizeBy: none
		sourceColumn: ProductKey

	column 'Gross Amount' = Sales[Amount]
		dataType: double
		formatString: $#,##0.00
		summarizeBy: sum

	partition Sales-Import = m
		mode: import
		source =
			let
			    Source = SalesSource
			in
			    Source

	partition Sales-Archive = m
		mode: import
		source =
			let
			    Source = SalesSource,
			    Filtered = Table.SelectRows(Source, each [Amount] <> null)
			in
			    Filtered
"""
    date_table = """table Calendar
	isHidden
	dataCategory: Time

	column Date
		dataType: dateTime
		isKey
		formatString: yyyy-mm-dd
		summarizeBy: none
		sourceColumn: Date

	column Year
		dataType: int64
		summarizeBy: none
		sourceColumn: Year

	hierarchy Calendar
		level Year
			column: Year
		level Date
			column: Date

	partition Calendar-Calc = calculated
		mode: import
		source = CALENDAR(DATE(2024,1,1), DATE(2026,12,31))
"""
    product = """table Product
	column ProductKey
		dataType: int64
		isHidden
		isKey
		summarizeBy: none
		sourceColumn: ProductKey

	column Product
		dataType: string
		summarizeBy: none
		sourceColumn: Product

	column Category
		dataType: string
		summarizeBy: none
		sourceColumn: Category

	partition Product-Import = m
		mode: import
		source =
			let
			    Source = ProductSource
			in
			    Source
"""
    customer = """table Customer
	isHidden

	column CustomerKey
		dataType: int64
		isHidden
		summarizeBy: none
		sourceColumn: CustomerKey

	column Customer
		dataType: string
		summarizeBy: none
		sourceColumn: Customer

	partition Customer-Import = m
		mode: import
		source =
			let
			    Source = CustomerSource
			in
			    Source
"""
    calc_group = """table 'Time Intelligence'
	calculationGroup
		precedence: 1

		calculationItem Current = SELECTEDMEASURE()

		calculationItem 'Prior Year' = CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR('Calendar'[Date]))

		calculationItem 'Year-over-Year Change' = SELECTEDMEASURE() - CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR('Calendar'[Date]))

		calculationItem 'Year-over-Year Percentage' = DIVIDE([Year-over-Year Change], CALCULATE(SELECTEDMEASURE(), SAMEPERIODLASTYEAR('Calendar'[Date])))
			formatStringDefinition = "0.00%"

		calculationItem 'Year-to-Date' = TOTALYTD(SELECTEDMEASURE(), 'Calendar'[Date])

	column 'Time Intelligence'
		dataType: string
		summarizeBy: none
		sourceColumn: Name
		sortByColumn: Ordinal

	column Ordinal
		dataType: int64
		formatString: 0
		summarizeBy: none
		sourceColumn: Ordinal
"""
    relationships = """relationship sales-date
	fromColumn: Sales.OrderDate
	toColumn: Calendar.Date
	fromCardinality: many
	toCardinality: one
	crossFilteringBehavior: oneDirection
	isActive

relationship sales-product
	fromColumn: Sales.ProductKey
	toColumn: Product.ProductKey
	fromCardinality: many
	toCardinality: one
	crossFilteringBehavior: bothDirections
	isActive

relationship sales-ship-date
	fromColumn: Sales.ShipDate
	toColumn: Calendar.Date
	fromCardinality: many
	toCardinality: one
	isActive: false
"""
    expressions = f"""expression SalesSource = let Source = Sql.Database("sentinel-sql.kinfield.example", "KinfieldSales") in Source meta [IsParameterQuery=false]

expression ProductSource = let Source = Sql.Database("sentinel-sql.kinfield.example", "KinfieldSales") in Source

expression CustomerSource = let Source = Sql.Database("sentinel-sql.kinfield.example", "{SENTINEL}") in Source
"""
    role = f"""role RegionReaders
	modelPermission: read

	tablePermission Sales = [Region] = "North"
	annotation Sentinel = {SENTINEL}

	tablePermission Customer
		metadataPermission: none
"""
    model = f"""model Model
	culture: en-US
	defaultPowerBIDataSourceVersion: powerBI_V3
	discourageImplicitMeasures
	annotation Description = {model_name}
	annotation DefinitionDescription = Kinfield Sales definition

	ref table Sales
	ref table Calendar
	ref table Product
	ref table Customer
	ref table 'Time Intelligence'
	ref role RegionReaders
	ref cultureInfo en-US
"""
    database = """database
	compatibilityLevel: 1600
"""
    culture = """cultureInfo en-US
"""
    parts = [
        _part("definition/database.tmdl", database),
        _part("definition/model.tmdl", model),
        _part("definition/relationships.tmdl", relationships),
        _part("definition/expressions.tmdl", expressions),
        _part("definition/tables/Sales.tmdl", sales),
        _part("definition/tables/Calendar.tmdl", date_table),
        _part("definition/tables/Product.tmdl", product),
        _part("definition/tables/Customer.tmdl", customer),
        _part("definition/tables/Time Intelligence.tmdl", calc_group),
        _part("definition/roles/RegionReaders.tmdl", role),
        _part("definition/cultures/en-US.tmdl", culture),
        _part(
            "definition.pbism",
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                "version": "5.0",
                "settings": {"qnaEnabled": False},
            },
        ),
        _part("definition/unknownPart.tmdl", "table Unknown\n\tannotation Note = unknown fictional part\n"),
    ]
    if malformed:
        parts.append({"path": "definition/tables/Broken.tmdl", "payload": "%%%not-base64%%%", "payloadType": "InlineBase64"})
        parts.append(_part("definition/tables/Malformed.tmdl", "this is not tmdl {{{"))
        parts.append({"path": "definition/external.tmdl", "payload": _b64("table External\n"), "payloadType": "ExternalFile"})
    if unsafe:
        parts.append(_part("../outside.tmdl", "table Outside\n"))
    return {"definition": {"format": "TMDL", "parts": parts, "simulatorNote": "Fictional TMDL definition"}}


def tmsl_definition(model_name: str) -> dict:
    model = {
        "compatibilityLevel": 1600,
        "model": {
            "culture": "en-US",
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "discourageImplicitMeasures": True,
            "annotations": [{"name": "Description", "value": model_name}],
            "expressions": [
                {
                    "name": "SalesSource",
                    "kind": "m",
                    "expression": 'let Source = Sql.Database("sentinel-sql.kinfield.example", "KinfieldSales") in Source',
                }
            ],
            "relationships": [
                {
                    "name": "sales-date",
                    "fromTable": "Sales",
                    "fromColumn": "OrderDate",
                    "toTable": "Calendar",
                    "toColumn": "Date",
                    "fromCardinality": "many",
                    "toCardinality": "one",
                    "isActive": True,
                },
                {
                    "name": "sales-ship-date",
                    "fromTable": "Sales",
                    "fromColumn": "ShipDate",
                    "toTable": "Calendar",
                    "toColumn": "Date",
                    "fromCardinality": "many",
                    "toCardinality": "one",
                    "isActive": False,
                },
            ],
            "roles": [
                {
                    "name": "RegionReaders",
                    "modelPermission": "read",
                    "tablePermissions": [
                        {"name": "Sales", "filterExpression": '[Region] = "North"'},
                        {"name": "Customer", "metadataPermission": "none"},
                    ],
                }
            ],
            "tables": [
                {
                    "name": "Sales",
                    "columns": [
                        {"name": "Amount", "dataType": "double", "sourceColumn": "Amount", "summarizeBy": "sum"},
                        {"name": "Region", "dataType": "string", "sourceColumn": "Region", "summarizeBy": "none"},
                        {"name": "OrderDate", "dataType": "dateTime", "sourceColumn": "OrderDate", "summarizeBy": "none"},
                        {"name": "ShipDate", "dataType": "dateTime", "sourceColumn": "ShipDate", "summarizeBy": "none"},
                    ],
                    "measures": [{"name": "Revenue", "expression": "SUM(Sales[Amount])", "formatString": "$#,##0.00"}],
                    "partitions": [
                        {
                            "name": "Sales-Import",
                            "mode": "import",
                            "source": {"type": "m", "expression": "let Source = SalesSource in Source"},
                        }
                    ],
                },
                {
                    "name": "Calendar",
                    "isHidden": True,
                    "columns": [
                        {"name": "Date", "dataType": "dateTime", "sourceColumn": "Date", "summarizeBy": "none", "isKey": True},
                    ],
                    "partitions": [
                        {
                            "name": "Calendar-Import",
                            "mode": "import",
                            "source": {"type": "m", "expression": "let Source = #table({\"Date\"}, {}) in Source"},
                        }
                    ],
                },
            ],
        },
    }
    return {
        "definition": {
            "format": "TMSL",
            "parts": [
                _part("model.bim", model),
                _part(
                    "definition.pbism",
                    {
                        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                        "version": "1.0",
                        "settings": {"qnaEnabled": False},
                    },
                ),
            ],
        }
    }
