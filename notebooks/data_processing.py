import os
import geopandas as gpd
import pandas as pd
from shapely.geometry import Polygon, MultiPolygon
from concurrent.futures import ProcessPoolExecutor
import geoplot
import matplotlib.pyplot as plt
from shapely.validation import make_valid
from os import listdir

# Define your MergeAssessmentsWithGrid function here

def make_valid(geom):
    if isinstance(geom, Polygon):
        return geom.buffer(0)
    elif isinstance(geom, MultiPolygon):
        valid_geoms = []
        for p in geom:
            valid_geoms.append(p.buffer(0))
        return MultiPolygon(valid_geoms)
    else:
        return geom

def MergeAssessmentsWithGrid(grid, assessment_df, assessment, report_date):
    data = []
    
    # Create spatial index for assessment_df
    assessment_sindex = assessment_df.sindex
    
    # Batch size for processing
    batch_size = 100
    
    for i in range(0, len(grid), batch_size):
        #print("Batch: ", i)
        batch = grid.iloc[i:i + batch_size]
        
        # Calculate intersections using spatial index
        possible_matches_index = list(assessment_sindex.intersection(batch['geometry'].unary_union.bounds))
        possible_matches = assessment_df.iloc[possible_matches_index]
        
        for index, orig in batch.iterrows():
            intersected = possible_matches[possible_matches.intersects(orig['geometry'])]
            
            local_rows = []
            for _, ref in intersected.iterrows():
                local_row = orig.copy()
                local_row['geometry'] = ref['geometry'].intersection(orig['geometry'])
                if "CS" in assessment_df.columns:
                    local_row['CS'] = ref['CS']
                    local_row['HA0'] = ref['HA0']
                    column_to_add = 'HA0'
                elif "ML1" in assessment_df.columns:
                    local_row['ML1'] = ref['ML1']
                    local_row['HA1'] = ref['HA1']
                    column_to_add = 'HA1'
                else:
                    local_row['ML2'] = ref['ML2']
                    local_row['HA2'] = ref['HA2']
                    column_to_add = 'HA2'
                local_row['report_date'] = report_date
                local_rows.append(local_row)
            
            data.extend(local_rows)
    
    df1 = gpd.GeoDataFrame(data, geometry='geometry')
    
    # Filter and optimize geometries
    df1 = df1[df1.area > 0.00002]
    df1.reset_index(drop=True, inplace=True)
    df1['geometry'] = df1['geometry'].buffer(0)
    df1['geometry'] = [MultiPolygon([feature]) if isinstance(feature, Polygon) else feature for feature in df1['geometry']]
    
    
    # Reorder and select columns
    columns_to_keep = ['FNID', 'EFF_YEAR', 'COUNTRY', 'ADMIN0', 'ADMIN1', 'ADMIN1FR', 'ADMIN1SP', 'ADMIN1PT', 'ADMIN2', 'ALIASES',
                       assessment, 'report_date', 'LZNAMEEN', 'LZCODE', 'geometry', column_to_add]
    

    print(columns_to_keep)
    
    df1 = df1[columns_to_keep]
    df1 = df1.drop_duplicates()
    
    return df1

def process_file(f, mypath, target_crs, grid):
    #print(f)
    print("../data_2023/fews_data/processed/" + f)
    report_date = f.split("_")[-2]
    assessment = f.split("_")[-1].split(".")[-2]
    #print(report_date)
    print(assessment)
    
    # Determine the additional column based on the assessment
    additional_column = None
    if assessment == "CS":
        additional_column = "HA0"
    elif assessment == "ML1":
        additional_column = "HA1"
    elif assessment == "ML2":
        additional_column = "HA2"
    
    # Define the columns to keep
    columns_to_keep = [assessment, 'geometry']
    if additional_column:
        columns_to_keep.append(additional_column)
    
    if os.path.isfile(mypath + "EA/EA_" + f):
        EA = gpd.read_file(mypath + "EA/EA_" + f)
        EA = EA[EA.columns[EA.columns.isin(columns_to_keep)]]
        #EA['geometry'] = EA['geometry'].apply(make_valid)
        EA = EA.to_crs(target_crs)
    else:
        EA = pd.DataFrame(columns=columns_to_keep)
    
    if os.path.isfile(mypath + "WA/WA_" + f):
        WA = gpd.read_file(mypath + "WA/WA_" + f)
        WA = WA[WA.columns[WA.columns.isin(columns_to_keep)]]
        #WA['geometry'] = WA['geometry'].apply(make_valid)
        WA = WA.to_crs(target_crs)
    else:
        WA = pd.DataFrame(columns=columns_to_keep)
    
    if os.path.isfile(mypath + "SA/SA_" + f):
        SA = gpd.read_file(mypath + "SA/SA_" + f)
        SA = SA[SA.columns[SA.columns.isin(columns_to_keep)]]
        #SA['geometry'] = SA['geometry'].apply(make_valid)
        SA['geometry'] = SA['geometry'].buffer(0)
        SA.reset_index(inplace=True)
        SA = SA.to_crs(target_crs)
    else:
        SA = pd.DataFrame(columns=columns_to_keep)
    
    assessment_df = gpd.GeoDataFrame(pd.concat([EA, WA, SA], ignore_index=True))
    #print("Datasets concatenated")
    print(len(assessment_df.index))

    if 'index' in assessment_df.columns:
        assessment_df.drop('index', axis=1, inplace=True)

    assessment_df.reset_index(drop=True, inplace=True)
    assessment_df = assessment_df.set_geometry('geometry')
    print(assessment_df.columns)
    
    df = MergeAssessmentsWithGrid(grid, assessment_df, assessment, report_date)
    #print("../data_2023/fews_data/processed/" + f)
    df.to_file("../data_2023/fews_data/processed/" + f)
