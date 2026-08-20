import sqlite3
import json
from pathlib import Path


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

# IMPORTANT:
# We use a NEW database file so the old database schema
# containing latitude/longitude cannot interfere.
DB_PATH = BASE_DIR / "data" / "lebroad_v2.db"


# ============================================================
# DATABASE CONNECTION
# ============================================================

def connect():
    """
    Create and return a connection to the LebRoad database.
    """

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    conn = sqlite3.connect(
        DB_PATH
    )

    conn.row_factory = sqlite3.Row

    return conn


# ============================================================
# INITIALIZE DATABASE
# ============================================================

def init_db():
    """
    Create the reports table if it does not already exist.
    """

    with connect() as conn:

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                created_at TEXT
                DEFAULT CURRENT_TIMESTAMP,

                image_path TEXT
                NOT NULL,

                annotated_image_path TEXT,

                area TEXT
                NOT NULL,

                street TEXT
                NOT NULL,

                landmark TEXT
                DEFAULT '',

                google_maps_url TEXT
                DEFAULT '',

                description TEXT
                DEFAULT '',

                damage_summary TEXT
                DEFAULT '',

                detections_json TEXT
                DEFAULT '[]',

                severity TEXT
                DEFAULT 'Low',

                severity_score REAL
                DEFAULT 0,

                road_condition_score INTEGER
                DEFAULT 100,

                status TEXT
                DEFAULT 'New',

                gov_notes TEXT
                DEFAULT ''
            )
            """
        )

        conn.commit()


# ============================================================
# ADD A NEW CITIZEN REPORT
# ============================================================

def add_report(
    image_path,
    annotated_image_path,
    area,
    street,
    landmark,
    google_maps_url,
    description,
    damage_summary,
    detections,
    severity,
    severity_score,
    road_condition_score,
):
    """
    Save a new road-damage report to the database.

    Returns the ID of the newly created report.
    """

    with connect() as conn:

        cursor = conn.execute(
            """
            INSERT INTO reports (

                image_path,
                annotated_image_path,

                area,
                street,
                landmark,
                google_maps_url,

                description,

                damage_summary,
                detections_json,

                severity,
                severity_score,
                road_condition_score,

                status,
                gov_notes
            )

            VALUES (
                ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?,
                'New', ''
            )
            """,

            (
                str(image_path),

                (
                    str(annotated_image_path)
                    if annotated_image_path
                    else None
                ),

                area,
                street,
                landmark,
                google_maps_url,

                description,

                damage_summary,

                json.dumps(
                    detections
                ),

                severity,

                float(
                    severity_score
                ),

                int(
                    road_condition_score
                ),
            )
        )

        conn.commit()

        return cursor.lastrowid


# ============================================================
# GET ALL REPORTS
# ============================================================

def get_reports(
    severity=None,
    status=None,
):
    """
    Retrieve reports from the database.

    Optional filters:
        severity
        status

    Reports are ordered by maintenance priority.
    """

    query = """
        SELECT *
        FROM reports
        WHERE 1 = 1
    """

    params = []


    # --------------------------------------------------------
    # PRIORITY FILTER
    # --------------------------------------------------------

    if (
        severity
        and severity != "All"
    ):

        query += """
            AND severity = ?
        """

        params.append(
            severity
        )


    # --------------------------------------------------------
    # STATUS FILTER
    # --------------------------------------------------------

    if (
        status
        and status != "All"
    ):

        query += """
            AND status = ?
        """

        params.append(
            status
        )


    # --------------------------------------------------------
    # ORDER REPORTS
    # --------------------------------------------------------

    query += """
        ORDER BY

        CASE severity

            WHEN 'High'
                THEN 4

            WHEN 'Medium'
                THEN 3

            WHEN 'Low'
                THEN 2

            WHEN 'No Damage'
                THEN 1

            ELSE 0

        END DESC,

        severity_score DESC,

        created_at DESC
    """


    with connect() as conn:

        rows = conn.execute(
            query,
            params
        ).fetchall()


        reports = []

        for row in rows:

            report = dict(row)

            # Convert JSON detections back into Python data
            try:

                report["detections"] = json.loads(
                    report.get(
                        "detections_json",
                        "[]"
                    )
                    or "[]"
                )

            except (
                json.JSONDecodeError,
                TypeError
            ):

                report["detections"] = []

            reports.append(
                report
            )


        return reports


# ============================================================
# GET ONE REPORT
# ============================================================

def get_report_by_id(
    report_id
):
    """
    Retrieve one report by its database ID.
    """

    with connect() as conn:

        row = conn.execute(
            """
            SELECT *
            FROM reports
            WHERE id = ?
            """,

            (
                report_id,
            )
        ).fetchone()


        if row is None:

            return None


        report = dict(row)


        try:

            report["detections"] = json.loads(
                report.get(
                    "detections_json",
                    "[]"
                )
                or "[]"
            )

        except (
            json.JSONDecodeError,
            TypeError
        ):

            report["detections"] = []


        return report


# ============================================================
# UPDATE GOVERNMENT REPORT
# ============================================================

def update_report(
    report_id,
    status,
    gov_notes,
):
    """
    Allow the government portal to update
    report status and internal notes.
    """

    allowed_statuses = [
        "New",
        "Under Review",
        "Scheduled",
        "Resolved",
    ]


    if status not in allowed_statuses:

        raise ValueError(
            f"Invalid report status: {status}"
        )


    with connect() as conn:

        conn.execute(
            """
            UPDATE reports

            SET
                status = ?,
                gov_notes = ?

            WHERE
                id = ?
            """,

            (
                status,
                gov_notes,
                report_id,
            )
        )

        conn.commit()


# ============================================================
# DELETE REPORT
# ============================================================

def delete_report(
    report_id
):
    """
    Delete a report from the database.
    Useful during development/testing.
    """

    with connect() as conn:

        conn.execute(
            """
            DELETE FROM reports
            WHERE id = ?
            """,

            (
                report_id,
            )
        )

        conn.commit()


# ============================================================
# DASHBOARD STATISTICS
# ============================================================

def get_stats():
    """
    Return statistics for the government dashboard.
    """

    with connect() as conn:


        # ----------------------------------------------------
        # TOTAL REPORTS
        # ----------------------------------------------------

        total = conn.execute(
            """
            SELECT COUNT(*)
            FROM reports
            """
        ).fetchone()[0]


        # ----------------------------------------------------
        # HIGH PRIORITY
        # ----------------------------------------------------

        high = conn.execute(
            """
            SELECT COUNT(*)
            FROM reports
            WHERE severity = 'High'
            """
        ).fetchone()[0]


        # ----------------------------------------------------
        # MEDIUM PRIORITY
        # ----------------------------------------------------

        medium = conn.execute(
            """
            SELECT COUNT(*)
            FROM reports
            WHERE severity = 'Medium'
            """
        ).fetchone()[0]


        # ----------------------------------------------------
        # LOW PRIORITY
        # ----------------------------------------------------

        low = conn.execute(
            """
            SELECT COUNT(*)
            FROM reports
            WHERE severity = 'Low'
            """
        ).fetchone()[0]


        # ----------------------------------------------------
        # NO DAMAGE
        # ----------------------------------------------------

        no_damage = conn.execute(
            """
            SELECT COUNT(*)
            FROM reports
            WHERE severity = 'No Damage'
            """
        ).fetchone()[0]


        # ----------------------------------------------------
        # NEW REPORTS
        # ----------------------------------------------------

        new = conn.execute(
            """
            SELECT COUNT(*)
            FROM reports
            WHERE status = 'New'
            """
        ).fetchone()[0]


        # ----------------------------------------------------
        # UNDER REVIEW
        # ----------------------------------------------------

        under_review = conn.execute(
            """
            SELECT COUNT(*)
            FROM reports
            WHERE status = 'Under Review'
            """
        ).fetchone()[0]


        # ----------------------------------------------------
        # SCHEDULED
        # ----------------------------------------------------

        scheduled = conn.execute(
            """
            SELECT COUNT(*)
            FROM reports
            WHERE status = 'Scheduled'
            """
        ).fetchone()[0]


        # ----------------------------------------------------
        # RESOLVED
        # ----------------------------------------------------

        resolved = conn.execute(
            """
            SELECT COUNT(*)
            FROM reports
            WHERE status = 'Resolved'
            """
        ).fetchone()[0]


    return {

        "total":
            total,

        "high":
            high,

        "medium":
            medium,

        "low":
            low,

        "no_damage":
            no_damage,

        "new":
            new,

        "under_review":
            under_review,

        "scheduled":
            scheduled,

        "resolved":
            resolved,
    }


# ============================================================
# GET REPORT COUNTS BY AREA
# ============================================================

def get_area_stats():
    """
    Return report counts grouped by area/city.
    """

    with connect() as conn:

        rows = conn.execute(
            """
            SELECT
                area,
                COUNT(*) AS report_count

            FROM reports

            GROUP BY area

            ORDER BY
                report_count DESC
            """
        ).fetchall()


        return [
            dict(row)
            for row in rows
        ]


# ============================================================
# DATABASE HEALTH CHECK
# ============================================================

def database_info():
    """
    Useful for checking which database file
    the application is currently using.
    """

    return {
        "database_path":
            str(DB_PATH),

        "database_exists":
            DB_PATH.exists(),
    }


# ============================================================
# INITIALIZE WHEN FILE IS IMPORTED
# ============================================================

init_db()