import zipfile, io, re
from openpyxl import load_workbook
from .model import *

def load_import(blob,name,defaults):
    if len(blob)>1_500_000: raise ValueError('file_size')
    lower=name.lower()
    if lower.endswith('.json'):
        try: return from_snapshot(blob)
        except (ValueError,TypeError) as e:
            if isinstance(e,ValueError) and str(e)=='version': raise
            from pydantic import ValidationError
            if isinstance(e,ValidationError): raise
            raise ValueError('bad_file') from None
    if lower.endswith('.csv'):
        rows=csv_records(blob)
        if not rows: raise ValueError('blank_file')
        return Scenario(members=rows,shared=defaults)
    if not lower.endswith('.xlsx'): raise ValueError('bad_file')
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            if sum(v.file_size for v in z.infolist())>12_000_000 or len(z.infolist())>200:
                raise ValueError('file_size')
            if any('vbaProject' in n or 'externalLinks/' in n for n in z.namelist()): raise ValueError('unsupported_xlsx')
        wb=load_workbook(io.BytesIO(blob),read_only=True,data_only=True,keep_links=False)
    except zipfile.BadZipFile: raise ValueError('bad_file') from None
    try:
        def pick(names):
            for n in wb.sheetnames:
                if re.sub('[^a-z]','',n.lower()) in names: return wb[n]
        def rows(ws):
            if ws is None: return []
            iterator=ws.iter_rows(max_row=20,max_col=90,values_only=True)
            for i,row in enumerate(iterator):
                if 'instructor_id' in row or 'shared_lease_monthly' in row:
                    keys=row; break
            else: return []
            return [clean_record(dict(zip(keys,row))) for row in iterator if row[0] is not None]
        m=rows(pick({'instructorprofile','instructors','members','sampleinstructors','instructortemplate','sample'}))
        if not m:
            for ws in wb.worksheets:
                found=rows(ws)
                if found and 'instructor_id' in found[0]:
                    m=found; break
        a=rows(pick({'sharedscenario','shared','settings'}))
        if not m: raise ValueError('blank_file')
        return Scenario(members=m,shared=a[0] if a else defaults)
    finally: wb.close()

