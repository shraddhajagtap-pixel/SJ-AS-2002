import numpy as np
import pandas as pd
from sqlalchemy import create_engine
from urllib.parse import quote
from datetime import datetime
import re

# -------------------------
# Database connections
# -------------------------
# source_engine = create_engine("mysql://rahul:%s@192.168.0.7:3306/assam_rera" % quote("Rahul@$2504"))
# target_engine = create_engine("mysql://Rahul:%s@192.168.0.70:3306/finalReraData" % quote("Rahul@2025"))

source_engine = create_engine("mysql://Shraddha:%s@localhost:3306/assam_rera" % quote("Smart@2025"))
# target_engine = create_engine("mysql://Shraddha:%s@localhost:3306/assam_rera" % quote("Smart@2025"))
target_engine = create_engine("mysql://shraddha:%s@192.168.0.116:3306/finalReraData" % quote("Efcdata@2025"))

# try:
#     with engine_self.begin() as connection:
#         sql = "SELECT * FROM punjab_rera.tbl_pb_rera_project_details where Month = %s "
#         project_df = pd.read_sql(sql, con=connection,params=(month,))
# except Exception as e:
#     print(f"database error {e}")

# -------------------------
# Step 1: Fetch main project data
# -------------------------


now = datetime.now()
month = now.strftime("%b")
year = now.year


query_asReraProjectFtbl = """
SELECT 
    t.Certificatenumber AS projectReraId,
    t.Projectname AS projectName,
    t.Projectlocation AS address,
    t.Projectdistrict AS city,
    t.promoter AS Promoter,
    REGEXP_SUBSTR(t.Projectlocation, '[1-9][0-9]{5}') AS pincode,
    CASE WHEN a.`Type` LIKE '%%Apartment/Shops/Other Buildings%%' THEN 'Mixed' ELSE 'Other' END AS propertyType,
    CASE 
        WHEN STR_TO_DATE(t.Expirydate, '%%d-%%m-%%Y') > CURDATE() THEN 'OnGoing' 
        WHEN STR_TO_DATE(t.Expirydate, '%%d-%%m-%%Y') < CURDATE() THEN 'Completed' 
        ELSE 'Unknown' 
    END AS projectStatus,
    STR_TO_DATE(t.Approvedate, '%%d-%%m-%%Y') AS projectStartDate,
    STR_TO_DATE(t.Expirydate, '%%d-%%m-%%Y') AS projectDateOfComplition,
    p.Mouzacircle AS village,
    p.SiteMobile,
    LOWER(p.SiteEmail) AS siteEmail,
    p.ContactPerson AS ContactPerson,
    p.ContactMobile,
    ROUND(a.totalAreaOfUnit * 10.7639, 2) AS totalAreaOfUnit,
    a.totalUnits,
    ROUND(b.AreaAcres * 10.7639, 2) AS totalProjectLand,
    'Assam' AS State
FROM (
    SELECT * FROM (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY Certificatenumber ORDER BY Serialno DESC) AS rnk 
        FROM tbl_assam_rera_main_details
        WHERE `Month` = %s
    ) x
    WHERE x.rnk = 1
) t
LEFT JOIN tbl_assam_rera_project_details p
    ON t.Certificatenumber = p.Rerano AND p.`Month` = %s
LEFT JOIN (
    SELECT Rerano, `Type`, SUM(CarpetAreaSqm) AS totalAreaOfUnit, SUM(NumberOfApartments) AS totalUnits 
    FROM tbl_assam_rera_unit_details
    WHERE `Month` = %s
    GROUP BY Rerano, `Type`
) a ON t.Certificatenumber = a.Rerano
LEFT JOIN (
    SELECT * FROM (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY Rerano ORDER BY SrNo DESC) AS rnk 
        FROM tbl_assam_rera_land_details
        WHERE LandUsage = 'total'
    ) x
    WHERE x.rnk = 1
) b ON t.Certificatenumber = b.Rerano
"""


# df_asReraProjectFtbl = pd.read_sql(query_asReraProjectFtbl, source_engine)
df_asReraProjectFtbl = pd.read_sql(query_asReraProjectFtbl, con=source_engine,params=(month,month,month))
print(f"Main project data fetched. Rows: {len(df_asReraProjectFtbl)}")

query_promoter_details = """
SELECT  Phonelandline as promoterPhone, EmailId as promoterEmail, District as promoterDist, Pin as promoterPin, WardNo as promoterWard, Landmark as promoterLandmark, 
RoadName, TownVillage, Rerano FROM tbl_assam_rera_promoter_details 
WHERE `Month` = %s
"""

df_promoter_details = pd.read_sql(query_promoter_details, source_engine,params=(month,))
print(f"Promoter details fetched. Rows: {len(df_promoter_details)}")

# -------------------------
# Merge data
# -------------------------
final_df = pd.merge(
    df_asReraProjectFtbl,
    df_promoter_details,
    left_on='projectReraId',
    right_on='Rerano',
    how='left'
)

# Add month column
final_df['monthFy'] = datetime.now().strftime('%b-%Y')  # e.g., '2025-%s'


remove_special_cols = ['projectName', 'Promoter', 'promoterName', 'RoadName']
title_case_cols = ['projectName','address','city', 'Promoter', 'propertyType', 
                   'projectStatus','village', 'ContactPerson', 'State', 
                   'promoterName', 'promoterDist','promoterLandmark', 
                   'RoadName', 'TownVillage']
lowercase_cols = ['EmailId', 'siteEmail']
length_check_cols = ['city','District','Landmark', 'RoadName', 'TownVillage']

# Clean and format columns safely
for col in final_df.columns:

    if col in remove_special_cols:
        final_df[col] = final_df[col].astype(str).apply(lambda x: re.sub(r'[^A-Za-z0-9\s]', ' ', x).strip())


    if col in title_case_cols:
        final_df[col] = final_df[col].astype(str).apply(
            lambda x: x.title().strip() if x and x.lower() != 'nan' else np.nan
        )

    if col in lowercase_cols:
        final_df[col] = final_df[col].astype(str).apply(
            lambda x: x.lower().strip() if x and x.lower() != 'nan' else np.nan
        )

    if col in length_check_cols:
        final_df[col] = final_df[col].apply(
            lambda x: x if pd.notna(x) and len(str(x).strip()) > 3 else np.nan
        )

# 🔹 1. Remove single-character promoterDist
if 'promoterDist' in final_df.columns:
    final_df['promoterDist'] = final_df['promoterDist'].apply(
        lambda x: x if pd.notna(x) and len(str(x).strip()) > 1 else np.nan
    )

# 🔹 2. promoterPin: must be numeric and start with '78'
if 'promoterPin' in final_df.columns:
    final_df['promoterPin'] = final_df['promoterPin'].apply(
        lambda x: str(x).strip() if re.fullmatch(r'78\d+', str(x).strip()) else np.nan
    )

print(f"✅ Final DataFrame prepared. Rows: {len(final_df)}")
# -------------------------
# Insert into target DB
# -------------------------
# table_name = 'asreraprojectftbl'
table_name = 'AsaamProjectFtbl'

final_df.drop(columns=['Rerano'], errors='ignore', inplace=True)

final_df['promoterLandmark'] = (
    final_df['promoterLandmark']
    .replace('None', np.nan)
)

final_df['RoadName'] = (
    final_df['RoadName']
    .replace('None', np.nan)
)


if not final_df.empty:
    final_df.to_sql(
        table_name,
        target_engine,
        if_exists='append',
        index=False,
        chunksize=500
    )
    print(f"Data inserted into '{table_name}' successfully. Rows inserted: {len(final_df)}")
else:
    print("No data to insert. DataFrame is empty.")
