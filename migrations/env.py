from alembic import context
from app.db import Base, engine
if context.is_offline_mode():
 context.configure(url=engine.url.render_as_string(hide_password=False),target_metadata=Base.metadata,literal_binds=True)
 with context.begin_transaction(): context.run_migrations()
else:
 with engine.connect() as connection:
  sqlite=connection.dialect.name=='sqlite'
  if sqlite:
   connection.exec_driver_sql('PRAGMA foreign_keys=OFF')
   connection.commit()
  try:
   context.configure(connection=connection,target_metadata=Base.metadata)
   with context.begin_transaction(): context.run_migrations()
   if sqlite:
    violations=connection.exec_driver_sql('PRAGMA foreign_key_check').all()
    if violations: raise RuntimeError('Migration left foreign key violations')
    connection.commit()
  finally:
   if sqlite:
    connection.rollback()
    connection.exec_driver_sql('PRAGMA foreign_keys=ON')
    connection.commit()
