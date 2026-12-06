import os

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./booking.db')

connect_args = {}
if DATABASE_URL.startswith('sqlite'):
    connect_args = {'check_same_thread': False}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def migrate_doctor_schema(database_engine=engine):
    with database_engine.begin() as connection:
        inspector = inspect(connection)
        tables = set(inspector.get_table_names())

        for old_table, new_table in (
            ('therapist_profiles', 'doctor_profiles'),
            ('therapist_services', 'doctor_services')
        ):
            if old_table in tables and new_table in tables:
                raise RuntimeError(
                    f'Cannot migrate database: both {old_table} and {new_table} exist'
                )
            if old_table in tables:
                connection.exec_driver_sql(
                    f'ALTER TABLE {old_table} RENAME TO {new_table}'
                )
                tables.remove(old_table)
                tables.add(new_table)

        for table in ('availability_slots', 'bookings'):
            if table not in tables:
                continue
            columns = {column['name'] for column in inspect(connection).get_columns(table)}
            if 'therapist_id' in columns and 'doctor_id' in columns:
                raise RuntimeError(
                    f'Cannot migrate database: {table} has both therapist_id and doctor_id'
                )
            if 'therapist_id' in columns:
                connection.exec_driver_sql(
                    f'ALTER TABLE {table} RENAME COLUMN therapist_id TO doctor_id'
                )

        if 'users' in tables:
            connection.execute(
                text("UPDATE users SET role = 'doctor' WHERE role = 'therapist'")
            )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
