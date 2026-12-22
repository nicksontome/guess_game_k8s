from .entities import Repository
import psycopg2


class PostgresRepository(Repository):
    def __init__(self, db_string):
        self.db_string = db_string
        self.conn = None
        self._create_game_table()

    def _execute(self, query, params=None, fetch=False):
        # Reabre a conexao se o Postgres reiniciou (ex.: pod recriado)
        for retry in (True, False):
            try:
                if self.conn is None or self.conn.closed:
                    self.conn = psycopg2.connect(self.db_string)
                # "with conn" faz commit no sucesso e rollback em caso de erro
                with self.conn, self.conn.cursor() as cursor:
                    cursor.execute(query, params)
                    return cursor.fetchone() if fetch else None
            except (psycopg2.OperationalError, psycopg2.InterfaceError):
                if self.conn is not None:
                    self.conn.close()
                if not retry:
                    raise

    def _create_game_table(self):
        # O lock evita que varias replicas criem a tabela ao mesmo tempo
        self._execute('''
            SELECT pg_advisory_xact_lock(1);
            CREATE TABLE IF NOT EXISTS game (
                game_id TEXT PRIMARY KEY,
                password TEXT,
                attempts INTEGER
            )
        ''')

    def store(self, game_id, data: dict):
        self._execute('''
            INSERT INTO game (game_id, password, attempts)
            VALUES (%s, %s, %s)
        ''', (game_id, data["password"], 0))

    def retrieve(self, game_id):
        result = self._execute('''
            SELECT game_id, password, attempts
            FROM game
            WHERE game_id = %s
        ''', (game_id,), fetch=True)

        if result:
            game_id, password, attempts = result
            return {"password": password, "attempts": attempts}
        return None
