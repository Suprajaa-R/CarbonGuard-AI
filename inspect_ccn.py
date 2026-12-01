import csv

path = 'CCN-Data-Library-main/data/CCN_synthesis/CCN_sites.csv'
with open(path, encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

print(f'Total sites: {len(rows)}')
print(f'Columns: {list(rows[0].keys())}')
print()
print('Sample rows with coords:')
count = 0
for r in rows:
    lat = r.get('latitude','')
    lon = r.get('longitude','')
    hab = r.get('habitat','')
    if lat and lon and hab and lat != 'NA':
        print(f'  site={r.get("site_id","")} | hab={hab} | lat={lat} | lon={lon} | country={r.get("country","")}')
        count += 1
    if count >= 10:
        break

print()
path2 = 'CCN-Data-Library-main/data/CCN_synthesis/CCN_cores.csv'
with open(path2, encoding='utf-8-sig') as f:
    reader2 = csv.DictReader(f)
    cores = list(reader2)
print(f'Total cores: {len(cores)}')
print(f'Core columns: {list(cores[0].keys())}')
print()
print('Sample cores:')
count2 = 0
for r in cores:
    lat = r.get('latitude','')
    lon = r.get('longitude','')
    hab = r.get('habitat','')
    stock = r.get('core_carbon_stock','') or r.get('carbon_stock','') or r.get('stocks_and_fluxes','')
    if lat and lon and lat != 'NA':
        print(f'  core={r.get("core_id","")} | hab={hab} | lat={lat} | lon={lon} | stock={stock}')
        count2 += 1
    if count2 >= 10:
        break
