from fastapi import HTTPException, Query
from logger import logger
import firebird.driver
import xml.etree.ElementTree as ET
from config import DB_CONFIG
from routers import router_patients

# --- konfigurace ---
ALLOWED_FIELDS = {
    "id": "IDPAC",
    "name": "JMENO",
    "surname": "PRIJMENI",
    "title_before": "TITUL",
    "title_after": "TITULZA",
    "gender": "POHLAVI",
    "language": "JAZYK",
    "birth_date": "DATNAR",
    "discarded": "VYRAZEN",
    "last_updated": "DATAKT",
}

ALLOWED_SORT_DIR = {"asc", "desc"}
ALLOWED_OPERATORS = {"eq", "gt", "lt", "like", "in"}
ALLOWED_LOGIC = {"and", "or"}

GENDER_MAP = {
    "male": "M",
    "m": "M",
    "female": "Z",
    "f": "Z",
}

CLASSIFICATION_MAP = {
    "true": "A",
    "false": "N",
    "1": "A",
    "0": "N",
    True: "A",
    False: "N",
}

DISCARDED_MAP = {
    "true": "A",
    "false": "N",
    "1": "A",
    "0": "N",
    True: "A",
    False: "N"
}

# --- filtry ---
def build_filters(filters: list[str] | None, logic: str):
    if not filters:
        return "", []

    conditions = []
    params = []

    for f in filters:
        try:
            field, op, value = f.split(":", 2)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid filter format: {f}")

        if field not in ALLOWED_FIELDS and field not in ("contact_phone", "contact_email"):
            raise HTTPException(status_code=400, detail=f"Invalid field: {field}")

        if op not in ALLOWED_OPERATORS:
            raise HTTPException(status_code=400, detail=f"Invalid operator: {op}")

        # --- gender ---
        if field == "gender":
            value = value.strip().lower()
            if value not in GENDER_MAP:
                raise HTTPException(status_code=400, detail="Invalid gender value")
            value = GENDER_MAP[value]
    
        # --- classification ---
        if field == "classification":
            value = value.strip().lower()
            if value not in CLASSIFICATION_MAP:
                raise HTTPException(status_code=400, detail="Invalid classification value")
            value = CLASSIFICATION_MAP[value]
        
        # --- discarded ---
        if field == "discarded":
            value = value.strip().lower()
            if value not in CLASSIFICATION_MAP:
                raise HTTPException(status_code=400, detail="Invalid discarded value")
            value = DISCARDED_MAP[value]

        # --- contact_phone / contact_email ---
        elif field in ("contact_phone", "contact_email"):
            typ = 1 if field == "contact_phone" else 3
            if op == "eq":
                conditions.append(f"""
                    EXISTS (
                        SELECT 1 FROM KARKONTAKT K
                        WHERE K.IDPAC = T2.IDPAC AND K.TYP = {typ} AND K.KONTAKT = ?
                    )
                """)
                params.append(value)
            elif op == "like":
                conditions.append(f"""
                    EXISTS (
                        SELECT 1 FROM KARKONTAKT K
                        WHERE K.IDPAC = T2.IDPAC AND K.TYP = {typ} AND K.KONTAKT CONTAINING ?
                    )
                """)
                params.append(value)
            elif op == "in":
                vals = [v.strip() for v in value.split(",")]
                subconds = " OR ".join(["K.KONTAKT = ?" for _ in vals])
                conditions.append(f"""
                    EXISTS (
                        SELECT 1 FROM KARKONTAKT K
                        WHERE K.IDPAC = T2.IDPAC AND K.TYP = {typ} AND ({subconds})
                    )
                """)
                params.extend(vals)
            else:
                raise HTTPException(status_code=400, detail=f"Operator {op} not supported for {field}")

        # --- standard fields ---
        else:
            column = ALLOWED_FIELDS[field]
            if op == "eq":
                conditions.append(f"T2.{column} = ?")
                params.append(value)
            elif op == "gt":
                conditions.append(f"T2.{column} > ?")
                params.append(value)
            elif op == "lt":
                conditions.append(f"T2.{column} < ?")
                params.append(value)
            elif op == "like":
                conditions.append(f"T2.{column} CONTAINING ?")
                params.append(value)
            elif op == "in":
                vals = [v.strip() for v in value.split(",")]
                placeholders = ",".join(["?"] * len(vals))
                conditions.append(f"T2.{column} IN ({placeholders})")
                params.extend(vals)

    joiner = " AND " if logic == "and" else " OR "
    where_clause = "WHERE " + joiner.join(conditions) if conditions else ""
    return where_clause, params


# --- endpoint ---
@router_patients.get("/basic", summary="Patients - basic data")
def patients_basic(
    limit: int | None = Query(9999999, ge=1, description="Number of records per page"),
    page: int | None = Query(1, ge=1, description="Page number"),
    sort_by: str | None = Query("id", description="Field to sort by"),
    sort_dir: str | None = Query("asc", description="Sort direction: asc/desc"),
    filters: list[str] | None = Query(
        None,
        description=(
            "Filter format: field:operator:value\n"
            "Operators: eq, gt, lt, like, in\n"
            "Examples:\n"
            "- filters=name:like:Jan\n"
            "- filters=surname:eq:Novak\n"
            "- filters=gender:eq:male\n"
            "- filters=language:in:cs,en,de\n"
            "- filters=birth_date:lt:1980-1-1\n"
            "- filters=contact_email:like:example.com\n\n"
            "Multiple filters: &filters=name:like:Jan&filters=surname:eq:Novak\n"
        )
    ),
    logic: str = Query("and", description="Logical operator between filters: and/or (default: and)"),
):
    try:
        conn = firebird.driver.connect(**DB_CONFIG)
        cur = conn.cursor()

        sort_dir = sort_dir.lower()
        logic = logic.lower()

        if sort_by not in ALLOWED_FIELDS:
            raise HTTPException(status_code=400, detail="Invalid sort_by")
        if sort_dir not in ALLOWED_SORT_DIR:
            raise HTTPException(status_code=400, detail="Invalid sort_dir")
        if logic not in ALLOWED_LOGIC:
            raise HTTPException(status_code=400, detail="Invalid logic")

        start = (page - 1) * limit + 1
        end = page * limit

        where_clause, params = build_filters(filters, logic)

        # --- COUNT ---
        count_query = f"SELECT COUNT(*) FROM KAR T2 {where_clause}"
        cur.execute(count_query, params)
        total_count = cur.fetchone()[0]
        total_pages = (total_count + limit - 1) // limit

        order_column = ALLOWED_FIELDS[sort_by]
        query = f"""
        SELECT
            T2.IDPAC as IDPAT,
            T2.JMENO as NAME,
            T2.PRIJMENI as SURNAME,
            T2.TITUL as TITLE_BEFORE,
            T2.TITULZA AS TITLE_AFTER,
            T2.POHLAVI as GENDER,
            T2.JAZYK as LANGUAGE,
            T2.DATNAR as BIRTHDATE,
            (
                SELECT T4.KONTAKT 
                FROM KARKONTAKT T4 
                WHERE T4.IDPAC = T2.IDPAC AND T4.TYP IN (1, 2)
                ORDER BY T4.PORADI ASC ROWS 1
            ) as CONTACT_PHONE,
            (
                SELECT T4.KONTAKT
                FROM KARKONTAKT T4
                WHERE T4.IDPAC = T2.IDPAC AND T4.TYP = 3
                ORDER BY T4.PORADI ASC ROWS 1
            ) as CONTACT_EMAIL,
            (
                SELECT '<classifications>' ||
                    list(
                        '<classification>' ||
                        '<id>' || KZ.ID || '</id>' ||
                        '<name>' || Z.NAZEV || '</name>' ||
                        '<color>' || coalesce(Z.BARVA, '') || '</color>' ||
                        '<date_from>' || coalesce(cast(KZ.DATUM as varchar(10)), '') || '</date_from>' ||
                        '<date_to>' || coalesce(cast(KZ.DATUMDO as varchar(10)), '') || '</date_to>' ||
                        '<note>' || coalesce(KZ.POZNAMKA, '') || '</note>' ||
                        '</classification>'
                    , '') || '</classifications>'
                FROM KARZARAZENI KZ
                JOIN ZARAZENI Z ON Z.IDZAR = KZ.IDZAR
                WHERE KZ.IDPAC = T2.IDPAC
            ) as CLASSIFICATIONS_XML,
            T2.VYRAZEN as DISCARDED,
            T2.DATAKT as LAST_UPDATED
        FROM KAR T2
        {where_clause}
        ORDER BY T2.{order_column} {sort_dir}
        ROWS {start} TO {end}
        """

        cur.execute(query, params)
        columns = [desc[0] for desc in cur.description]
        rows = []

        for row in cur.fetchall():
            def gender(): return {"M": "male", "Z": "female"}.get(row[columns.index("GENDER")])
            def language(): return {"0": "cs","1": "en","2": "de","3": "ru","4": "sk","5": "pl","6": "it"}.get(row[columns.index("LANGUAGE")])
            def birth_date(): val = row[columns.index("BIRTHDATE")]; return val.isoformat() if hasattr(val, "strftime") else val
            def discarded(): val = row[columns.index("DISCARDED")]; return True if val=="A" else False if val=="N" else None
            def last_updated(): val = row[columns.index("LAST_UPDATED")]; return val.isoformat() if hasattr(val, "strftime") else val

            def classifications():
                xml = row[columns.index("CLASSIFICATIONS_XML")]
                if not xml: return None
                root = ET.fromstring(xml)
                result = []
                for clsf in root.findall("classification"):
                    def val(tag): t = clsf.findtext(tag); return t if t and t.strip() else None
                    color = val("color")
                    if color:
                        try: color = f"#{int(color):06X}"
                        except: color=None
                    result.append({
                        "id": val("id"),
                        "name": val("name"),
                        "color": color,
                        "date_from": val("date_from"),
                        "date_to": val("date_to"),
                        "note": val("note"),
                    })
                return result

            rows.append({
                "id": row[columns.index("IDPAT")],
                "name": row[columns.index("NAME")],
                "surname": row[columns.index("SURNAME")],
                "title_before": row[columns.index("TITLE_BEFORE")],
                "title_after": row[columns.index("TITLE_AFTER")],
                "gender": gender(),
                "language": language(),
                "birth_date": birth_date(),
                "contact": {
                    "phone": row[columns.index("CONTACT_PHONE")],
                    "email": row[columns.index("CONTACT_EMAIL")],
                },
                "classifications": classifications(),
                "discarded": discarded(),
                "last_updated": last_updated(),
            })

        return {
            "meta": {"total_count": total_count, "total_pages": total_pages, "page": page, "limit": limit},
            "data": rows
        }

    except HTTPException:
        raise
    except firebird.driver.DatabaseError as e:
        logger.error(f"Database error {str(e)}")
        raise HTTPException(status_code=500, detail="Database error")
    except Exception as e:
        logger.error(f"Internal error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal error")
    finally:
        if 'conn' in locals():
            conn.close()