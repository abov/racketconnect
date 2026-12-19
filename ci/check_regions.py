"""Offline check of the border clip in ingestion/overpass.py (uses the cached border WKT files) and that the dbt `regions` var matches regions.json.

Run: python ci/check_regions.py   (fetches a border from the OSM REST API only if its cache file is missing)
     python ci/check_regions.py --config-only   (offline, no shapely: only the dbt var / fips checks; this one runs in CI)
"""
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ingestion"))
import overpass  # noqa: E402

# (lat, lon, expected region)
POINTS = [
    (38.9560, -119.9440, "CA"),   # South Lake Tahoe, CA side of Stateline
    (38.9680, -119.9420, "NV"),   # Stateline NV casino corridor
    (38.9500, -120.0300, "CA"),   # Lake Tahoe west shore, deep CA side
    (34.05, -118.25, "CA"),       # Los Angeles
    (36.17, -115.14, "NV"),       # Las Vegas
    (39.53, -119.81, "NV"),       # Reno
    (45.52, -122.68, "OR"),       # Portland
    (44.05, -123.09, "OR"),       # Eugene
    (44.06, -121.31, "OR"),       # Bend
    (42.19, -122.71, "OR"),       # Ashland, just north of the California line
    (41.73, -122.63, "CA"),       # Yreka, just south of it
    (42.22, -121.78, "OR"),       # Klamath Falls
    (44.03, -116.96, "OR"),       # Ontario, on the Idaho line
    (43.60, -116.20, "ID"),       # Boise, Idaho
    (45.64, -122.66, "WA"),       # Vancouver, across the Columbia from Portland
    (47.61, -122.33, "WA"),       # Seattle
    (47.66, -117.43, "WA"),       # Spokane, near the Idaho line
    (46.28, -119.28, "WA"),       # Richland (Tri-Cities)
    (48.75, -122.48, "WA"),       # Bellingham, near the Canadian border
    (48.43, -123.37, "BC"),       # Victoria, British Columbia (was None before BC)
    (47.67, -116.78, "ID"),       # Coeur d'Alene, Idaho
    (46.40, -116.99, "ID"),       # Lewiston, Idaho (Clarkston WA is across the Snake)
    (42.87, -112.45, "ID"),       # Pocatello, Idaho
    (40.76, -111.89, "UT"),       # Salt Lake City, Utah
    (21.31, -157.86, "HI"),       # Honolulu (Oahu)
    (19.72, -155.09, "HI"),       # Hilo (Hawaii island)
    (20.89, -156.47, "HI"),       # Kahului (Maui)
    (21.98, -159.37, "HI"),       # Lihue (Kauai)
    (19.64, -155.99, "HI"),       # Kailua-Kona (Hawaii island)
    (21.0, -158.9, None),         # open ocean between Oahu and Kauai
    (33.45, -112.07, "AZ"),       # Phoenix
    (32.22, -110.97, "AZ"),       # Tucson
    (35.20, -111.65, "AZ"),       # Flagstaff
    (36.91, -111.46, "AZ"),       # Page, near the Utah line
    (34.48, -114.32, "AZ"),       # Lake Havasu City, on the Colorado River
    (32.68, -114.40, "AZ"),       # Yuma area, across the river from California
    (31.34, -110.94, "AZ"),       # Nogales, Arizona
    (37.10, -113.58, "UT"),       # St. George, Utah
    (35.53, -108.74, "NM"),       # Gallup, New Mexico (was None before NM)
    (35.08, -106.65, "NM"),       # Albuquerque
    (35.69, -105.94, "NM"),       # Santa Fe
    (32.32, -106.76, "NM"),       # Las Cruces, near the Texas line
    (36.73, -108.22, "NM"),       # Farmington, Four Corners
    (33.39, -104.52, "NM"),       # Roswell
    (32.70, -103.14, "NM"),       # Hobbs, near the Texas line
    (35.17, -103.72, "NM"),       # Tucumcari
    (33.81, -109.31, "AZ"),       # near Springerville, Arizona (NM line)
    (37.17, -104.50, "CO"),       # Trinidad, Colorado
    (39.74, -104.99, "CO"),       # Denver
    (40.01, -105.27, "CO"),       # Boulder
    (38.83, -104.82, "CO"),       # Colorado Springs
    (40.59, -105.08, "CO"),       # Fort Collins, near the Wyoming line
    (39.06, -108.55, "CO"),       # Grand Junction, near the Utah line
    (37.28, -107.88, "CO"),       # Durango, near the New Mexico line
    (41.14, -104.82, "WY"),       # Cheyenne, Wyoming, on the Colorado line (was None before WY)
    (40.52, -101.65, "NE"),       # Imperial, Nebraska, east of the Colorado line (was None before NE)
    # Stage 1 (ADR 0050): central and northern states. Census cartographic-boundary lines until the owner's Overpass session records OSM relation IDs.
    (44.98, -93.27, "MN"),        # Minneapolis
    (46.79, -92.10, "MN"),        # Duluth, across the bay from Superior, Wisconsin
    (46.70, -92.10, "WI"),        # Superior, Wisconsin
    (44.02, -92.47, "MN"),        # Rochester, Minnesota
    (46.87, -96.74, "MN"),        # Moorhead, Minnesota, across the Red River from Fargo
    (46.88, -96.82, "ND"),        # Fargo, North Dakota
    (46.81, -100.78, "ND"),       # Bismarck
    (47.93, -97.05, "ND"),        # Grand Forks, North Dakota
    (47.93, -96.98, "MN"),        # East Grand Forks, Minnesota, across the Red River
    (43.65, -93.37, "MN"),        # Albert Lea, near the Iowa line
    (43.15, -93.20, "IA"),        # Mason City, Iowa, just south of it
    (49.90, -97.14, "MB"),        # Winnipeg, Manitoba
    (41.59, -93.62, "IA"),        # Des Moines
    (41.98, -91.67, "IA"),        # Cedar Rapids
    (41.52, -90.58, "IA"),        # Davenport, on the Mississippi
    (41.50, -90.50, "IL"),        # Moline, Illinois, across the river
    (41.26, -95.82, "IA"),        # Council Bluffs, Iowa
    (41.26, -96.00, "NE"),        # Omaha, Nebraska, across the Missouri River
    (42.50, -96.40, "IA"),        # Sioux City, Iowa
    (39.10, -94.55, "MO"),        # Kansas City, Missouri
    (39.12, -94.70, "KS"),        # Kansas City, Kansas, across State Line Road
    (38.98, -94.67, "KS"),        # Overland Park, Kansas
    (38.63, -90.20, "MO"),        # St. Louis
    (38.62, -90.08, "IL"),        # East St. Louis, Illinois, across the Mississippi
    (37.21, -93.29, "MO"),        # Springfield, Missouri
    (37.08, -94.51, "MO"),        # Joplin, Missouri, near the Kansas and Oklahoma lines
    (38.95, -92.33, "MO"),        # Columbia, Missouri
    (39.77, -94.85, "MO"),        # St. Joseph, Missouri
    (39.56, -95.12, "KS"),        # Atchison, Kansas, across the Missouri River
    (39.71, -91.36, "MO"),        # Hannibal, Missouri
    (39.93, -91.41, "IL"),        # Quincy, Illinois, across the river
    (36.24, -90.06, "MO"),        # Kennett, Missouri, near the Arkansas line
    (34.75, -92.29, "AR"),        # Little Rock
    (36.06, -94.16, "AR"),        # Fayetteville, Arkansas
    (35.39, -94.40, "AR"),        # Fort Smith, on the Oklahoma line
    (33.44, -94.10, "TX"),        # Texarkana, Texas
    (33.43, -94.00, "AR"),        # Texarkana, Arkansas, across State Line Avenue
    (35.15, -90.18, "AR"),        # West Memphis, Arkansas
    (35.15, -90.00, "TN"),        # Memphis, Tennessee, across the Mississippi
    # Louisiana stage 1 (ADR 0050; ADR 0049: the whole state, so both banks of the Mississippi). OSM relation 224922 verified on Overpass 2026-12-15.
    (32.51, -92.12, "LA"),        # Monroe, Louisiana, south of the Arkansas line (was None before LA)
    (32.5160, -93.7321, "LA"),    # Bossier City, across the Red River from Shreveport
    (32.5449, -94.3674, "TX"),    # Marshall, Texas, west of the Shreveport-Bossier metro
    (32.4793, -94.0690, "TX"),    # Waskom, Texas, just west of the Louisiana line
    (33.2673, -93.2393, "AR"),    # Magnolia, Arkansas, north of Haynesville, Louisiana
    (32.9604, -93.1346, "LA"),    # Haynesville, Louisiana, just south of the Arkansas line
    (33.2076, -92.6663, "AR"),    # El Dorado, Arkansas
    (30.2266, -93.2174, "LA"),    # Lake Charles
    (30.0802, -94.1266, "TX"),    # Beaumont, Texas, across the Sabine from Louisiana
    (31.1435, -93.2610, "LA"),    # Leesville, Louisiana, near the Texas line
    (30.9202, -93.9966, "TX"),    # Jasper, Texas, across the Sabine
    (29.9511, -90.0715, "LA"),    # New Orleans, east bank of the Mississippi
    (29.9146, -90.0540, "LA"),    # Gretna, west bank across the river
    (30.4515, -91.1871, "LA"),    # Baton Rouge, east bank
    (30.4524, -91.2093, "LA"),    # Port Allen, west bank across the river
    (30.2752, -89.7812, "LA"),    # Slidell, east of Lake Pontchartrain (Florida parishes)
    (30.4755, -90.1001, "LA"),    # Covington, north shore of Lake Pontchartrain
    (30.5044, -90.4612, "LA"),    # Hammond
    (30.7799, -91.3762, "LA"),    # St. Francisville, east bank, near the Mississippi line
    (31.1043, -91.2993, "MS"),    # Woodville, Mississippi, just north of it
    (30.5255, -89.6784, "MS"),    # Picayune, Mississippi, east of the Pearl River line
    (30.3674, -89.0928, "MS"),    # Gulfport, Mississippi, inside Louisiana's bounding box
    (31.5568, -91.4251, "LA"),    # Vidalia, Louisiana, west bank
    (31.5604, -91.4032, "MS"),    # Natchez, Mississippi, across the river
    (32.4082, -91.1869, "LA"),    # Tallulah, Louisiana
    (32.3526, -90.8779, "MS"),    # Vicksburg, Mississippi, across the river
    (30.2241, -92.0198, "LA"),    # Lafayette
    (29.5958, -90.7195, "LA"),    # Houma
    (31.3113, -92.4451, "LA"),    # Alexandria
    # New York stage 1 (ADR 0050, ADR 0056). OSM relation 61320 verified on Overpass 2026-12-15; border points are on the right side of each line (checked against the relation's polygon). Neighbour points are None only while that state or province is not covered.
    (40.7580, -73.9855, "NY"),    # New York City (Manhattan)
    (40.6782, -73.9442, "NY"),    # Brooklyn
    (40.5795, -74.1502, "NY"),    # Staten Island
    (40.9312, -73.8988, "NY"),    # Yonkers
    (40.8677, -73.9212, "NY"),    # Inwood, Manhattan, across the Harlem River from the Bronx and the Hudson from Fort Lee
    (42.8864, -78.8784, "NY"),    # Buffalo
    (43.1566, -77.6088, "NY"),    # Rochester
    (43.0481, -76.1474, "NY"),    # Syracuse
    (42.6526, -73.7562, "NY"),    # Albany
    (42.7284, -73.6918, "NY"),    # Troy
    (43.0831, -73.7846, "NY"),    # Saratoga Springs
    (42.0987, -75.9180, "NY"),    # Binghamton
    (44.6995, -73.4529, "NY"),    # Plattsburgh, across Lake Champlain from Vermont
    (41.0359, -71.9545, "NY"),    # Montauk, the east end of Long Island
    (43.9748, -75.9108, "NY"),    # Watertown
    (42.0970, -79.2353, "NY"),    # Jamestown, near the Pennsylvania line
    (41.0018, -73.6657, "NY"),    # Port Chester, on the Connecticut line
    (42.9009, -73.3490, "NY"),    # Hoosick Falls, near the Vermont line
    (41.3751, -74.6935, "NY"),    # Port Jervis, where New York, New Jersey and Pennsylvania meet
    (42.0073, -76.5047, "NY"),    # Waverly, on the Pennsylvania line
    (43.0962, -79.0377, "NY"),    # Niagara Falls, New York
    (44.9298, -74.8947, "NY"),    # Massena, on the St. Lawrence
    (40.7178, -74.0431, "NJ"),    # Jersey City, New Jersey, across the Hudson from Manhattan
    (40.7440, -74.0324, "NJ"),    # Hoboken, New Jersey
    (40.7357, -74.1724, "NJ"),    # Newark, New Jersey
    (40.8509, -73.9701, "NJ"),    # Fort Lee, New Jersey, across the Hudson from Manhattan
    (41.0262, -73.6282, "CT"),    # Greenwich, Connecticut, across the Byram River from Port Chester
    (41.0534, -73.5387, "CT"),    # Stamford, Connecticut
    (42.8781, -73.1968, "VT"),    # Bennington, Vermont, east of Hoosick Falls
    (44.4759, -73.2121, "VT"),    # Burlington, Vermont, across Lake Champlain
    (41.4090, -75.6624, "PA"),    # Scranton, Pennsylvania
    (42.1292, -80.0851, "PA"),    # Erie, Pennsylvania
    (41.3687, -74.7010, "PA"),    # Matamoras, Pennsylvania, across the Delaware from Port Jervis
    (41.9784, -76.5155, "PA"),    # Sayre, Pennsylvania, across the line from Waverly
    (43.6532, -79.3832, "ON"),    # Toronto, Ontario (was None before ON, ADR 0060)
    (43.0896, -79.0849, "ON"),    # Niagara Falls, Ontario, across the Niagara River
    (45.4215, -75.6972, "ON"),    # Ottawa, Ontario
    (45.0213, -74.7307, "ON"),    # Cornwall, Ontario, across the St. Lawrence from Massena
    (45.5017, -73.5673, "QC"),    # Montreal, Quebec (was None before QC, ADR 0057)
    (41.1710, -71.5775, "RI"),    # Block Island, Rhode Island, off Montauk
    # Massachusetts stage 1 (ADR 0050, ADR 0056). OSM relation 61315 verified on Overpass 2026-12-15. Border points are on the right side of each line; neighbours are None while Rhode Island, Connecticut, New Hampshire and Vermont are not covered.
    (42.3601, -71.0589, "MA"),           # Boston
    (42.3736, -71.1097, "MA"),           # Cambridge, across the Charles from Boston
    (42.2626, -71.8023, "MA"),           # Worcester
    (42.1015, -72.5898, "MA"),           # Springfield
    (42.6334, -71.3162, "MA"),           # Lowell
    (42.4501, -73.2454, "MA"),           # Pittsfield, in the Berkshires
    (42.0584, -70.1786, "MA"),           # Provincetown, the tip of Cape Cod
    (41.6531, -70.2822, "MA"),           # Hyannis, Cape Cod
    (41.6821, -69.9597, "MA"),           # Chatham, the elbow of Cape Cod
    (41.5515, -70.6148, "MA"),           # Falmouth, the Cape's south-west corner
    (41.2835, -70.0995, "MA"),           # Nantucket island
    (41.389, -70.513, "MA"),             # Edgartown, Martha's Vineyard
    (41.6362, -70.9342, "MA"),           # New Bedford
    (41.7015, -71.155, "MA"),            # Fall River, on the Rhode Island line
    (41.9445, -71.2856, "MA"),           # Attleboro, near Pawtucket
    (42.707, -71.1631, "MA"),            # Lawrence, near New Hampshire
    (42.7762, -71.0773, "MA"),           # Haverhill, on the New Hampshire line
    (42.8126, -70.8773, "MA"),           # Newburyport
    (42.6159, -70.662, "MA"),            # Gloucester, Cape Ann
    (42.7001, -73.1087, "MA"),           # North Adams, near Vermont and New York
    (42.1959, -73.3629, "MA"),           # Great Barrington, near New York and Connecticut
    (42.0501, -72.5828, "MA"),           # Longmeadow, on the Connecticut line
    (42.5875, -72.5995, "MA"),           # Greenfield, near Vermont and New Hampshire
    (42.3251, -72.6412, "MA"),           # Northampton
    (41.824, -71.4128, "RI"),            # Providence, Rhode Island
    (41.8787, -71.3826, "RI"),           # Pawtucket, Rhode Island, across the line from Attleboro
    (41.4901, -71.3128, "RI"),           # Newport, Rhode Island
    (42.7654, -71.4676, "NH"),           # Nashua, New Hampshire
    (42.8365, -71.095, "NH"),            # Plaistow, New Hampshire, across the line from Haverhill
    (42.9337, -72.2781, "NH"),           # Keene, New Hampshire
    (41.7658, -72.6734, "CT"),           # Hartford, Connecticut
    (41.9959, -72.5917, "CT"),           # Enfield, Connecticut, across the line from Longmeadow
    (41.9151, -71.9084, "CT"),           # Putnam, Connecticut
    (42.8509, -72.5579, "VT"),           # Brattleboro, Vermont
    (42.1773, -73.5235, "NY"),           # Hillsdale, New York, across the line from Great Barrington
    (42.6526, -73.7562, "NY"),           # Albany, New York, west of the Berkshires
    (37.69, -97.34, "KS"),        # Wichita
    (39.05, -95.68, "KS"),        # Topeka
    (37.75, -100.02, "KS"),       # Dodge City
    (39.35, -101.71, "KS"),       # Goodland, Kansas, near the Colorado line
    (39.31, -102.27, "CO"),       # Burlington, Colorado, just west of it
    (37.04, -100.92, "KS"),       # Liberal, Kansas, near the Oklahoma line
    (36.68, -101.48, "OK"),       # Guymon, Oklahoma
    (40.81, -96.70, "NE"),        # Lincoln
    (41.87, -103.67, "NE"),       # Scottsbluff, Nebraska, near the Wyoming line
    (41.14, -102.98, "NE"),       # Sidney, Nebraska
    (40.63, -103.21, "CO"),       # Sterling, Colorado, just south of the Nebraska line
    (36.15, -95.99, "OK"),        # Tulsa
    (34.60, -98.39, "OK"),        # Lawton
    (33.99, -96.37, "OK"),        # Durant, Oklahoma, across the Red River from Texas
    (33.64, -96.61, "TX"),        # Sherman, Texas
    (33.91, -98.49, "TX"),        # Wichita Falls, Texas, near the Oklahoma line
    (36.06, -102.52, "TX"),       # Dalhart, Texas, Panhandle
    (36.73, -102.51, "OK"),       # Boise City, Oklahoma, Panhandle
    (36.45, -103.18, "NM"),       # Clayton, New Mexico, west of Oklahoma's Panhandle
    (43.55, -96.73, "SD"),        # Sioux Falls, near the Minnesota and Iowa lines
    (44.08, -103.23, "SD"),       # Rapid City
    (45.46, -98.49, "SD"),        # Aberdeen, South Dakota
    (44.49, -103.86, "SD"),       # Spearfish, near the Wyoming line
    (44.41, -104.38, "WY"),       # Sundance, Wyoming, just west of it
    (45.78, -108.50, "MT"),       # Billings
    (46.87, -114.00, "MT"),       # Missoula
    (45.68, -111.04, "MT"),       # Bozeman
    (47.50, -111.30, "MT"),       # Great Falls
    (48.20, -114.31, "MT"),       # Kalispell
    (48.39, -115.55, "MT"),       # Libby, Montana, near the Idaho line
    (48.28, -116.55, "ID"),       # Sandpoint, Idaho
    (45.22, -112.64, "MT"),       # Dillon, Montana
    (45.18, -113.90, "ID"),       # Salmon, Idaho, across the Continental Divide
    (44.66, -111.10, "MT"),       # West Yellowstone, Montana, on the Idaho line
    (44.80, -106.96, "WY"),       # Sheridan, Wyoming, just south of Montana
    (49.69, -112.83, "AB"),       # Lethbridge, Alberta
    (42.85, -106.32, "WY"),       # Casper
    (43.48, -110.76, "WY"),       # Jackson, Wyoming
    (41.31, -105.59, "WY"),       # Laramie
    (44.29, -105.50, "WY"),       # Gillette
    (41.59, -109.20, "WY"),       # Rock Springs
    (41.27, -110.96, "WY"),       # Evanston, Wyoming, on the Utah line
    (40.65, -111.50, "UT"),       # Park City, Utah, just south of it
    (42.72, -110.93, "WY"),       # Afton, Wyoming, near the Idaho line
    (42.32, -111.30, "ID"),       # Montpelier, Idaho, just west of it
    (40.46, -109.53, "UT"),       # Vernal, Utah, near the Colorado and Wyoming lines
    (36.80, -114.07, "NV"),       # Mesquite, Nevada, on the Arizona line
    (34.85, -114.61, "CA"),       # Needles, California, across the river from Arizona
    (64.1814, -51.6941, "GL"),    # Nuuk
    (66.9395, -53.6735, "GL"),    # Sisimiut
    (69.2198, -51.0986, "GL"),    # Ilulissat
    (60.7167, -46.0333, "GL"),    # Qaqortoq
    (68.7098, -52.8699, "GL"),    # Aasiaat
    (77.4670, -69.2270, "GL"),    # Qaanaaq, the far north-west (Avannaata)
    (64.1466, -21.9426, "IS"),    # Reykjavik, inside Greenland's box but its own region (ADR 0055)
    (65.6835, -18.1105, "IS"),    # Akureyri
    (65.2669, -14.3948, "IS"),    # Egilsstadir, the east
    (66.0749, -23.1350, "IS"),    # Isafjordur, the Westfjords
    (63.4427, -20.2734, "IS"),    # Vestmannaeyjar (Westman Islands)
    (62.0100, -6.7700, None),     # Torshavn, Faroe Islands, outside both
    (82.5018, -62.3481, "NU"),    # Alert, Nunavut, inside Greenland's box across Nares Strait
    (63.7467, -68.5170, "NU"),    # Iqaluit, Nunavut
    (32.5150, -117.0382, "MX"),   # Tijuana
    (32.5350, -117.0290, "MX"),   # Tijuana, just south of the San Ysidro crossing
    (32.5560, -117.0460, "CA"),   # San Ysidro, San Diego
    (32.6650, -115.4678, "MX"),   # Mexicali
    (32.6790, -115.4990, "CA"),   # Calexico
    (31.3040, -110.9440, "MX"),   # Nogales, Sonora (was None before MX)
    (32.4800, -114.7770, "MX"),   # San Luis Rio Colorado, Sonora
    (32.4870, -114.7820, "AZ"),   # San Luis, Arizona
    (31.7600, -106.4850, "TX"),   # El Paso, Texas (across the Rio Grande from Ciudad Juarez)
    (29.7604, -95.3698, "TX"),    # Houston
    (32.7767, -96.7970, "TX"),    # Dallas
    (30.2672, -97.7431, "TX"),    # Austin
    (29.4241, -98.4936, "TX"),    # San Antonio
    (26.2034, -98.2300, "TX"),    # McAllen (Rio Grande Valley)
    (35.2220, -101.8313, "TX"),   # Amarillo, Panhandle
    (25.9017, -97.4975, "TX"),    # Brownsville, on the Rio Grande
    (25.8690, -97.5030, "MX"),    # Matamoros, across the river from Brownsville
    (27.5036, -99.5075, "TX"),    # Laredo
    (27.4800, -99.5160, "MX"),    # Nuevo Laredo
    (32.7357, -97.1081, "TX"),    # Arlington (DFW)
    (30.0, -94.0, "TX"),          # Beaumont area, near the Louisiana line
    (32.5007, -93.7502, "LA"),    # Shreveport, Louisiana (was None before LA)
    (35.4676, -97.5164, "OK"),    # Oklahoma City, Oklahoma (was None before OK)
    (31.6900, -106.4250, "MX"),   # Ciudad Juarez
    (21.1619, -86.8515, "MX"),    # Cancun
    (20.9674, -89.5926, "MX"),    # Merida
    (19.4326, -99.1332, "MX"),    # Mexico City
    (49.28, -123.12, "BC"),       # Vancouver, British Columbia
    (49.02, -122.80, "BC"),       # White Rock, just north of the Washington line
    (48.99, -122.76, "WA"),       # Blaine, Washington, just south of it
    (49.88, -119.50, "BC"),       # Kelowna
    (50.67, -120.33, "BC"),       # Kamloops
    (53.92, -122.75, "BC"),       # Prince George
    (49.50, -117.29, "BC"),       # Castlegar, Kootenays
    (51.18, -115.57, "AB"),       # Banff, Alberta, east of the Continental Divide
    (51.05, -114.07, "AB"),       # Calgary, Alberta
    (60.72, -135.06, "YT"),       # Whitehorse, Yukon
    (46.81, -71.21, "QC"),        # Quebec City
    (45.48, -75.70, "QC"),        # Gatineau, across the river from Ottawa
    (45.42, -75.70, "ON"),        # Ottawa, Ontario (inside Quebec's box, outside its polygon)
    (45.40, -71.89, "QC"),        # Sherbrooke
    (48.45, -68.52, "QC"),        # Rimouski, the lower St Lawrence
    (44.48, -73.21, "VT"),        # Burlington, Vermont (not covered), inside Quebec's box
    (43.2557, -79.8711, "ON"),    # Hamilton
    (48.3809, -89.2477, "ON"),    # Thunder Bay
    (49.7667, -94.4894, "ON"),    # Kenora, near the Manitoba line
    (61.2181, -149.9003, "AK"),   # Anchorage
    (64.8378, -147.7164, "AK"),   # Fairbanks
    (58.3019, -134.4197, "AK"),   # Juneau
    (55.3422, -131.6461, "AK"),   # Ketchikan, the panhandle
    (51.8800, -176.6400, "AK"),   # Adak, Aleutians (west of 180, first box)
    (52.9300, 172.9000, "AK"),    # Attu, Aleutians (east of 180, the second box)
    (30.3322, -81.6557, "FL"),    # Jacksonville
    (27.9506, -82.4572, "FL"),    # Tampa
    (25.7617, -80.1918, "FL"),    # Miami
    (30.4383, -84.2807, "FL"),    # Tallahassee
    (30.6944, -87.2000, "FL"),    # Pensacola
    (31.4000, -84.5000, "GA"),    # Georgia side of the line, outside Florida
    (35.2271, -80.8431, "NC"),    # Charlotte
    (35.7796, -78.6382, "NC"),    # Raleigh
    (35.5951, -82.5515, "NC"),    # Asheville, the mountains
    (34.2257, -77.9447, "NC"),    # Wilmington, the coast
    (35.9568, -75.6240, "NC"),    # Nags Head, Outer Banks
    (34.8526, -82.3940, "SC"),    # Greenville, South Carolina: across the line, in SC
    (37.5407, -77.4360, "VA"),    # Richmond, Virginia: north of the line, in VA
    (36.3134, -82.3535, "TN"),    # Johnson City, Tennessee: across the line, in TN
    (60.7212, -135.0568, "YT"),   # Whitehorse, Yukon: inside Alaska's box, outside its polygon
    (64.7300, 177.5100, None),    # Anadyr, Chukotka: east of 180, north of the Aleutian box
    (28.6139, 77.2090, "IU"),     # New Delhi (ADR 0071)
    (19.0760, 72.8777, "IU"),     # Mumbai
    (13.0827, 80.2707, "IU"),     # Chennai
    (22.5726, 88.3639, "IU"),     # Kolkata
    (11.6234, 92.7265, "IU"),     # Port Blair, Andaman Islands, far offshore
    (27.7172, 85.3240, None),     # Kathmandu, Nepal, inside India's box
    (23.8103, 90.4125, None),     # Dhaka, Bangladesh, inside the box
    (6.9271, 79.8612, None),      # Colombo, Sri Lanka, inside the box to the south
    (-23.5505, -46.6333, "BR"),   # Sao Paulo (ADR 0071)
    (-22.9068, -43.1729, "BR"),   # Rio de Janeiro
    (-15.7939, -47.8828, "BR"),   # Brasilia
    (-3.1190, -60.0217, "BR"),    # Manaus, deep in the Amazon
    (-27.5954, -48.5480, "BR"),   # Florianopolis
    (-3.8547, -32.4247, "BR"),    # Fernando de Noronha, far offshore
    (-25.5469, -54.5882, "BR"),   # Foz do Iguacu
    (-25.5163, -54.6162, None),   # Ciudad del Este, Paraguay, across the Parana from Foz do Iguacu
    (-4.2530, -69.9380, "BR"),    # Tabatinga
    (-4.2153, -69.9406, None),    # Leticia, Colombia, next to Tabatinga
    (-30.8895, -55.5329, "BR"),   # Santana do Livramento
    (-30.9000, -55.5500, None),   # Rivera, Uruguay, the twin town across the street
    (-25.2637, -57.5759, None),   # Asuncion, Paraguay, inside Brazil's box
]


def check_dbt_var() -> int:
    """The dbt macros read the regions var in transform/dbt_project.yml; it must equal the boxes in regions.json (ADR 0028)."""
    var = yaml.safe_load((Path(__file__).resolve().parent.parent / "transform" / "dbt_project.yml").read_text(encoding="utf-8"))["vars"]["regions"]
    want = {code: overpass.region_dbt_var(code) for code in overpass.REGIONS}
    ok = var == want and list(var) == list(want)
    print(f"{'ok  ' if ok else 'FAIL'} dbt_project.yml vars.regions matches ingestion/regions.json")
    if not ok:
        print(f"  dbt: {var}\n  json: {want}")
    fips = [c["fips"] for c in overpass.REGIONS.values() if c["fips"]]   # blank = outside the US
    ok2 = all(len(f) == 2 and f.isdigit() for f in fips) and len(set(fips)) == len(fips)
    print(f"{'ok  ' if ok2 else 'FAIL'} Census fips codes are unique two-digit strings {fips}")
    return (not ok) + (not ok2)


def check_ids() -> int:
    """ADR 0075: every region has a unique canonical `id` and a `kind`; the id format matches the kind and `country` matches the id prefix."""
    import re
    cfg = json.loads((Path(__file__).resolve().parent.parent / "ingestion" / "regions.json").read_text(encoding="utf-8"))["regions"]
    bad, seen = [], {}
    for key, c in cfg.items():
        rid, kind = c.get("id", ""), c.get("kind", "")
        country = c.get("country", "US")
        if kind == "country":
            ok = re.fullmatch(r"[A-Z]{2}", rid) is not None and country == rid and "subdivision" not in c
        elif kind == "subdivision":
            ok = re.fullmatch(r"[A-Z]{2}-[A-Z0-9]{1,3}", rid) is not None and rid.split("-")[0] == country and c.get("subdivision", rid) == rid
        else:
            ok = False
        if not ok:
            bad.append(f"{key}: id {rid!r} kind {kind!r} country {country!r}")
        if rid in seen:
            bad.append(f"{key}: duplicate id {rid} (also {seen[rid]})")
        seen[rid] = key
    if len(set(cfg)) != len(cfg):
        bad.append("duplicate stored keys")
    print(f"{'ok  ' if not bad else 'FAIL'} every region has a unique id and kind, format matches kind, country matches id prefix (ADR 0075)")
    for b in bad:
        print("  " + b)
    return len(bad)


def check_outlines() -> int:
    """Every state in regions.json needs its state line in app/data/state_outline.json (drawn under the pins). A new state fails CI
    until `python ingestion/add_state_outline.py` has added it."""
    fc = json.loads((Path(__file__).resolve().parent.parent / "app" / "data" / "state_outline.json").read_text(encoding="utf-8"))
    have = {f["properties"]["name"] for f in fc["features"]}
    code_to_name = {c: n.replace("_", " ").title() for n, c in overpass.STATE_AREAS.items()}
    light = [c for c in overpass.REGIONS if overpass.REGIONS[c].get("light_outline")]   # config-only: the light line lives in us_ca_outline.json
    missing = [code_to_name[c] for c in overpass.REGIONS if code_to_name[c] not in have and c not in light]
    stray = sorted(code_to_name[c] for c in light if code_to_name[c] in have)
    print(f"{'ok  ' if not missing and not stray else 'FAIL'} state_outline.json has a state line for every region in regions.json except the light-outline ones")
    if missing:
        print(f"  missing: {missing}; run python ingestion/add_state_outline.py (needs the cached data/raw/*_border.wkt) and commit app/data/state_outline.json")
    if stray:
        print(f"  light_outline, drop from state_outline.json: {stray}")
    return bool(missing or stray)


def check_us_ca_outline() -> int:
    """app/data/us_ca_outline.json draws every US state (and DC) and Canadian province or territory that is not a covered region. It must
    hold exactly those 64 minus the covered ones, so a new region fails CI until `python ingestion/build_us_ca_outline.py` is rerun."""
    fc = json.loads((Path(__file__).resolve().parent.parent / "app" / "data" / "us_ca_outline.json").read_text(encoding="utf-8"))
    have = sorted(f["properties"]["code"] for f in fc["features"])
    covered = {f"{cfg['country']}-{code}" for code, cfg in overpass.REGIONS.items() if cfg["country"] in ("US", "CA") and not cfg.get("light_outline")}
    bad = sorted(c for c in have if c in covered)
    ok = len(have) == len(set(have)) == 64 - len(covered) and not bad
    print(f"{'ok  ' if ok else 'FAIL'} us_ca_outline.json has {len(have)} lines: every US state, DC and Canadian province left out of regions.json (want {64 - len(covered)})")
    if not ok:
        print(f"  also covered (should be dropped): {bad}; rerun python ingestion/build_us_ca_outline.py and commit app/data/us_ca_outline.json")
    return not ok


def check_is_gl_outline() -> int:
    """app/data/is_gl_outline.json draws Iceland's 8 regions (IS-1 to IS-8) and Greenland's 5 municipalities (GL-AV, GL-KU, GL-QE, GL-QT,
    GL-SM; dropped once the country is a covered region), 13 in all (docs/greenland_iceland_plan.md). Rebuild with `python ingestion/build_is_gl_outline.py`."""
    fc = json.loads((Path(__file__).resolve().parent.parent / "app" / "data" / "is_gl_outline.json").read_text(encoding="utf-8"))
    have = sorted(f["properties"]["code"] for f in fc["features"])
    want = sorted([f"IS-{i}" for i in range(1, 9)] + ["GL-AV", "GL-KU", "GL-QE", "GL-QT", "GL-SM"])
    covered = {cfg["country"] for cfg in overpass.REGIONS.values()}   # GL joined regions.json 2026-12-15 (ADR 0054): its country line is in state_outline.json, so its 5 municipality lines go
    want = [c for c in want if c[:2] not in covered]
    ok = have == want
    print(f"{'ok  ' if ok else 'FAIL'} is_gl_outline.json has {len(have)} lines (want {len(want)}: 8 Iceland regions, plus Greenland's 5 municipalities while GL is not a region)")
    if not ok:
        print(f"  missing: {sorted(set(want) - set(have))}; unexpected: {sorted(set(have) - set(want))}; rerun python ingestion/build_is_gl_outline.py and commit app/data/is_gl_outline.json")
    return not ok


def check_br_state_outline() -> int:
    """app/data/br_state_outline.json draws Brazil's 27 federative units (BR-AC ... BR-TO). Rebuild with `python ingestion/build_br_state_outline.py`."""
    fc = json.loads((Path(__file__).resolve().parent.parent / "app" / "data" / "br_state_outline.json").read_text(encoding="utf-8"))
    n = len({f["properties"]["code"] for f in fc["features"]})
    ok = n == 27
    print(f"{'ok  ' if ok else 'FAIL'} br_state_outline.json has {n} lines (want 27 federative units)")
    return not ok


def main() -> int:
    bad = check_dbt_var() + check_ids() + check_outlines() + check_us_ca_outline() + check_is_gl_outline() + check_br_state_outline()
    if "--config-only" in sys.argv:
        return 1 if bad else 0
    # region_at skips a region with no OSM relation and no cached border (stage 1, ADR 0050), so a point that expects such a region
    # can only be tested once its border is in data/raw (the raw-data release lacked MT, ND and OK on 2026-12-16). Say so, don't fail.
    noborder = {c for c, cfg in overpass.REGIONS.items() if not cfg["relation"] and not Path(cfg["cache"]).exists()}
    for lat, lon, want in POINTS:
        if want in noborder:
            print(f"skip ({lat}, {lon}) want {want}: no border for {want} yet (no OSM relation, no cached border file)")
            continue
        got = overpass.region_at(lat, lon)
        ok = got == want
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} ({lat}, {lon}) want {want} got {got}")
    for area, pts in {"tahoe": [(38.9560, -119.9440), (38.9680, -119.9420)], "lv": [(36.17, -115.14)]}.items():
        for lat, lon in pts:
            ok = overpass.keep(lat, lon, area)
            bad += not ok
            print(f"{'ok  ' if ok else 'FAIL'} keep {area} ({lat}, {lon})")
    ok = not overpass.keep(36.17, -115.14, "california")
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} Las Vegas not kept for --area california")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
