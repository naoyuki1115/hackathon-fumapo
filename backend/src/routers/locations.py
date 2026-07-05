from fastapi import APIRouter, HTTPException
import psycopg
from src.database import get_db_connection
from src.schemas import LocationResponse

router = APIRouter(prefix="/api/locations", tags=["Locations"])

@router.get("/{location_id}", response_model=LocationResponse)
def get_location_details(location_id: str):
    """
    Retrieve location details (facility, floor, area, equipment) by location ID.
    Used to pre-fill the complaint form when a QR code is scanned or a location is selected from the map.
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, facility_name, floor, area_name, equipment_name 
                    FROM locations 
                    WHERE id = %s;
                    """,
                    (location_id,)
                )
                row = cur.fetchone()
                
                if not row:
                    raise HTTPException(
                        status_code=404, 
                        detail=f"Location with ID '{location_id}' not found."
                    )
                
                return LocationResponse(
                    id=row[0],
                    facility_name=row[1],
                    floor=row[2],
                    area_name=row[3],
                    equipment_name=row[4]
                )
    except psycopg.Error as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database error while querying location: {e}"
        )
