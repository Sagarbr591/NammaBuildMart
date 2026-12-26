"""Database adapter. MySQL primary; SQLite available for self-contained local demo/tests."""
import os, sqlite3
from pathlib import Path
from contextlib import contextmanager
from flask import current_app, g

ROOT=Path(__file__).resolve().parent

def mysql_connect(database=True):
    import pymysql
    opts=dict(host=os.getenv('NB_DB_HOST','127.0.0.1'),port=int(os.getenv('NB_DB_PORT','3306')),
              user=os.getenv('NB_DB_USER','root'),password=os.getenv('NB_DB_PASSWORD',''),
              charset='utf8mb4',cursorclass=pymysql.cursors.DictCursor,autocommit=True,connect_timeout=5)
    if database: opts['database']='nammabuild_mart'
    return pymysql.connect(**opts)

class Database:
    def __init__(self,mode,filename):
        self.mode=mode
        if mode=='sqlite':
            self.conn=sqlite3.connect(filename,timeout=10,isolation_level=None)
            self.conn.row_factory=sqlite3.Row
            self.conn.execute('PRAGMA foreign_keys=ON')
        else:
            self.conn=mysql_connect()
            self.conn.cursor().execute("SET time_zone = '+05:30'")
    def execute(self,sql,args=()):
        if self.mode=='mysql': sql=sql.replace('?','%s')
        else: sql=sql.replace(' FOR UPDATE','')
        c=self.conn.cursor()
        c.execute(sql,args)
        return c
    def rows(self,sql,args=()):
        c=self.execute(sql,args)
        try:return [dict(x) for x in c.fetchall()]
        finally:c.close()
    def one(self,sql,args=()):
        c=self.execute(sql,args)
        try:
            row=c.fetchone()
            return dict(row) if row is not None else None
        finally:c.close()
    def write(self,sql,args=()):
        c=self.execute(sql,args)
        try:return c.rowcount,c.lastrowid
        finally:c.close()
    @contextmanager
    def transaction(self):
        if self.mode=='sqlite':self.conn.execute('BEGIN IMMEDIATE')
        else:self.conn.begin()
        try:
            yield self
        except BaseException:
            self.conn.rollback();raise
        else:self.conn.commit()

def db():
    if 'db' not in g:g.db=Database(current_app.config['DB_MODE'],current_app.config['SQLITE_FILE'])
    return g.db

def close_db(_=None):
    con=g.pop('db',None)
    if con:con.conn.close()

def init_schema(mode,filename):
    if mode=='sqlite':
        conn=sqlite3.connect(filename);conn.executescript((ROOT/'db/sqlite.sql').read_text(encoding='utf-8'));conn.close()
    else:
        conn=mysql_connect(False)
        # Static schema contains no semicolons in string literals or procedure bodies.
        script=(ROOT/'db/mysql.sql').read_text(encoding='utf-8')
        with conn.cursor() as cur:
            for statement in script.split(';'):
                if statement.strip():cur.execute(statement)
        conn.close()
