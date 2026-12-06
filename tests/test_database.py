from sqlalchemy import create_engine, inspect, text

from app.database import migrate_doctor_schema


def test_migrate_legacy_doctor_schema():
    engine = create_engine('sqlite:///:memory:')
    with engine.begin() as connection:
        connection.exec_driver_sql(
            'CREATE TABLE users (id INTEGER PRIMARY KEY, role VARCHAR(20))'
        )
        connection.exec_driver_sql(
            'CREATE TABLE therapist_profiles (id INTEGER PRIMARY KEY)'
        )
        connection.exec_driver_sql(
            'CREATE TABLE therapist_services (id INTEGER PRIMARY KEY)'
        )
        connection.exec_driver_sql(
            'CREATE TABLE availability_slots (id INTEGER PRIMARY KEY, therapist_id INTEGER)'
        )
        connection.exec_driver_sql(
            'CREATE TABLE bookings (id INTEGER PRIMARY KEY, therapist_id INTEGER)'
        )
        connection.execute(
            text("INSERT INTO users (id, role) VALUES (1, 'therapist')")
        )

    migrate_doctor_schema(engine)

    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    assert 'doctor_profiles' in tables
    assert 'doctor_services' in tables
    assert 'therapist_profiles' not in tables
    assert 'therapist_services' not in tables
    for table in ('availability_slots', 'bookings'):
        columns = {column['name'] for column in inspector.get_columns(table)}
        assert 'doctor_id' in columns
        assert 'therapist_id' not in columns

    with engine.connect() as connection:
        assert connection.scalar(text('SELECT role FROM users WHERE id = 1')) == 'doctor'
