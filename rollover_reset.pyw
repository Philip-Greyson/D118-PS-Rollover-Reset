"""Script to reset custom fields that we use for automation purposes after summer rollover.
Only works for custom fields in extension tables, though could be fairly easily modified to modify built in fields.
Would need to have a separate update function or dynamically determine whether it is built in or not.

Put the table.field and then desired value as entries in the FIELDS dictionary.
Script will only update students who have values that do not equal the desired value to save calls/time.

https://github.com/Philip-Greyson/D118-PS-Rollover-Reset

Needs oracledb: pip install oracledb --upgrade
Needs the ACME powerschool library downloaded from https://easyregpro.com/acme.php for easier API access
"""

# importing module
import acme_powerschool
import oracledb  # needed for connection to PowerSchool server (ordcle database)
import datetime
import os
import json

# setup db connection
DB_UN = os.environ.get('POWERSCHOOL_READ_USER')  # username for read-only database user
DB_PW = os.environ.get('POWERSCHOOL_DB_PASSWORD')  # the password for the database account
DB_CS = os.environ.get('POWERSCHOOL_PROD_DB')  # the IP address, port, and database name to connect to
print(f'DBUG: Database Username: {DB_UN} |Password: {DB_PW} |Server: {DB_CS}')  # debug so we can see where oracle is trying to connect to/with

d118_client_id = os.environ.get("POWERSCHOOL_API_ID")
d118_client_secret = os.environ.get("POWERSCHOOL_API_SECRET")

FIELDS = {'u_chronicabsenteeism.auto_unex_notified_1': 0, 'u_chronicabsenteeism.auto_unex_notified_2': 0, 'u_chronicabsenteeism.auto_unex_notified_3': 0, 'u_chronicabsenteeism.auto_mh_notified_1': 0, 'u_chronicabsenteeism.auto_mh_notified_2': 0, 'u_chronicabsenteeism.chronicletter_sem1_notified': 0, 'u_chronicabsenteeism.chronicletter_sem1_sent': 0, 'u_chronicabsenteeism.chronicletter_sem2_notified': 0, 'u_chronicabsenteeism.chronicletter_sem2_sent': 0, 'u_chronicabsenteeism.mentalhealth_notified': 0, 'u_chronicabsenteeism.mentalhealth_notified_2': 0, 'u_chronicabsenteeism.mentalhealth_notified_3': 0, 'u_chronicabsenteeism.chronicletter_sem1_date': None, 'u_chronicabsenteeism.chronicletter_sem2_date': None, 'u_students_extension.studyhall': None}

TABLE_SQL_TO_API = {'u_students_extension': 'u_def_ext_students0'}  # provide a mapping between what the API calls some extension tables and what the SQL tables are really called

def ps_update_custom_field(table: str, field: str, dcid: int, value: any) -> str:
    """Function to do the update of a custom field in a student extension table, so that the large json does not need to be used every time an update is needed elsewhere."""
    # print(f'DBUG: table {table}, field {field}, student DCID {dcid}, value {value}')
    try:
        ps = acme_powerschool.api('d118-powerschool.info', client_id=d118_client_id, client_secret=d118_client_secret)  # create ps object via the API to do requests on
        data = {
            'students' : {
                'student': [{
                    '@extensions': table,
                    'id' : str(dcid),
                    'client_uid' : str(dcid),
                    'action' : 'UPDATE',
                    '_extension_data': {
                        '_table_extension': [{
                            'name': table,
                            '_field': [{
                                'name': field,
                                'value': value
                            }]
                        }]
                    }
                }]
            }
        }
        result = ps.post(f'ws/v1/student?extensions={table}', data=json.dumps(data))
        statusCode = result.json().get('results').get('result').get('status')
    except Exception as er:
        print(f'ERROR while trying to update custom field {field} in table {table} for student DCID {dcid}: {er}')
        print(f'ERROR while trying to update custom field {field} in table {table} for student DCID {dcid}: {er}')
        return 'ERROR'
    if statusCode != 'SUCCESS':
        print(f"ERROR: Could not update field {field}  in table {table} for student DCID {dcid}, status {result.json().get('results').get('result')}")
        print(f"ERROR: Could not update field {field}  in table {table} for student DCID {dcid}, status {result.json().get('results').get('result')}", file=log)
    else:
        print(f'DBUG: Successfully updated field {field} in table {table} for student DCID {dcid} to {value}')
        print(f'DBUG: Successfully updated field {field} in table {table} for student DCID {dcid} to {value}', file=log)
    return statusCode

if __name__ == '__main__':
    with open('rolloverLog.txt', 'w') as log:
        startTime = datetime.datetime.now()
        startTime = startTime.strftime('%H:%M:%S')
        print(f'INFO: Execution started at {startTime}')
        print(f'INFO: Execution started at {startTime}', file=log)
        # create the connecton to the PowerSchool database
        with oracledb.connect(user=DB_UN, password=DB_PW, dsn=DB_CS) as con:
            with con.cursor() as cur:  # start an entry cursor
                print(f'INFO: Connection established to PS database on version: {con.version}')
                print(f'INFO: Connection established to PS database on version: {con.version}', file=log)
                for tableField in FIELDS:  # go through each key in the dictionary
                    try:
                        newValue = FIELDS[tableField]  # get the value for the key
                        # print(f'{tableField}:{newValue}')  # debug, print the key value pairs again which are the table + field names and then their value
                        table = tableField.split('.')[0]  # get the table part of the overall table and field string - the part before the period
                        tableSQL = TABLE_SQL_TO_API.get(table, table)  # get the SQL name of the table if it is different, otherwise just return the same value
                        field = tableField.split('.')[1]  # get the actual field name - the part after the field
                        print(f'{table} - {field} - {newValue}')
                        if newValue == None:
                            queryString = f'SELECT studentsdcid, {field} FROM {tableSQL} WHERE {field} IS NOT NULL'  # construct the query string to return student DCIDs if they have a value in the field
                        else:
                            queryString = f'SELECT studentsdcid, {field} FROM {tableSQL} WHERE {field} != {newValue}'  # construct the query string to return just the student DCIDs that dont have a value that we want
                        cur.execute(queryString)
                        students = cur.fetchall()
                        if len(students) > 0:
                            print(f'Found {len(students)} without the value of {newValue}')
                            for student in students:
                                try:
                                    print(f'INFO: Student - {student[0]} has current value {student[1]}, will be reset to {newValue}')
                                    print(f'INFO: Student - {student[0]} has current value {student[1]}, will be reset to {newValue}', file=log)
                                    result = ps_update_custom_field(table, field, student[0], newValue)  # do the updating of the custom field with the helper function
                                    print(f'{result}')  # debug
                                except Exception as er:
                                    print(f'ERROR when updating table {table} and field {field} for student with DCID {student[0]} to {newValue}: {er}')
                                    print(f'ERROR when updating table {table} and field {field} for student with DCID {student[0]} to {newValue}: {er}', file=log)
                        else:
                            print('No students need updating for this field')
                    except Exception as er:
                        print(f'ERROR when processing table {table} and field {field} to get students without the new value {newValue}')
                        print(f'ERROR when processing table {table} and field {field} to get students without the new value {newValue}', file=log)


