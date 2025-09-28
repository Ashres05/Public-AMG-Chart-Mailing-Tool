import pandas as pd
import os
import snowflake.connector
from dotenv import load_dotenv
from pathlib import Path
from cryptography.hazmat.primitives import serialization
import textwrap

"""
Titles for charts, sent with chart dataframe in a tuple as another argument.
"""
DAILY_US_SPOTIFY_AMG_WATCH = 1
DAILY_US_SPOTIFY_MARKET_WATCH = 2
DAILY_GLOBAL_SPOTIFY_AMG_WATCH = 3
DAILY_GLOBAL_SPOTIFY_MARKET_WATCH = 4
DAILY_US_APPLE_AMG_WATCH = 5
DAILY_US_APPLE_MARKET_WATCH = 6
DAILY_US_YOUTUBE_MUSIC_VIDEOS_AMG_WATCH = 7
DAILY_US_YOUTUBE_MUSIC_VIDEOS_MARKET_WATCH = 8
DAILY_GLOBAL_YOUTUBE_MUSIC_VIDEOS_AMG_WATCH = 9
DAILY_GLOBAL_YOUTUBE_MUSIC_VIDEOS_MARKET_WATCH = 10
DAILY_US_SPOTIFY_MARKET_WATCH_TOP5 = 11
DAILY_GLOBAL_SPOTIFY_MARKET_WATCH_TOP5 = 12
DAILY_US_APPLE_MARKET_WATCH_TOP5 = 13
DAILY_US_YOUTUBE_MARKET_WATCH_TOP5 = 14
DAILY_GLOBAL_YOUTUBE_MARKET_WATCH_TOP5 = 15

# Labels to filter for in AMG-only chart reports
UPPER_TARGET_LABELS = ['Atlantic Recording Corp',
                        'Elektra Entertainment Gro',
                        'TenThousand Projects Hold',
                        'Theory Entertainment LLC',
                        'Roadrunner',
                        'Warner Music Inc.']
LOWER_TARGET_LABELS = ['ATL', 'ARP', 'Atlantic', '300E',
                        '3WE', 'TK1', 'EEG', 'NELK',
                        '300 Entertainment', 'Elektra',
                        '10K Projects']

# Columns dropped before final report
COLUMNS_TO_DROP = ['LABEL_LOWER_LEVEL', 'LABEL_MAIN', 'ISRC', 'FAMILY_ID', 'INVALID_AMG_ISRC']

class Chart:
    """
    Class chart initalized by an ID and chart dataframe.
    """

    def __init__(self, id, df):
        self._id = id
        self._df = df
    
    def get_id(self):
        """
        Returns ID attribute
        """
        return self._id

    def get_df(self):
        """
        Returns dataframe attribute
        """
        return self._df


class Snowflake:
    """
    Snowflake connection class.
    """
    def __init__(self, creds):
        """
        Initialize the Snowflake connection using provided credentials.
        """
        self._creds = creds
        self.conn = None
        
    def __enter__(self):
        """
        Returns self to build context manager.
        """
        try:
            self.conn = snowflake.connector.connect(**self._creds)
            return self
        except Exception as e:
            raise SnowflakeConnectionError(f"Failed to connect to Snowflake: {e}")

    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Ensure the Snowflake connection is closed when the object exits a context manager.
        """
        if hasattr(self, 'conn') and self.conn:
            self.conn.close()
 
    def query(self, sql: str) -> pd.DataFrame:
        """
        Execute a SQL query and return the results as a pandas DataFrame.
        """
        if not self.conn:
            raise SnowflakeConnectionError("Snowflake connection is not established.")
 
        try:
            return pd.read_sql(sql, con=self.conn)
        except snowflake.connector.errors.ProgrammingError as e:
            raise SnowflakeConnectionError(f"An error occurred while executing the query: {e}")
        except Exception as e:
            raise SnowflakeConnectionError(f"Unexpected error: {e}")


class SnowflakeConnectionError(Exception):
    """
    Custom Snowflake Connection Error.
    """
    pass


def get_snowflake_connection():
    """
    Retrieves Snowflake connection from snowflake_secrets.env file in local
    directory. Parses a private key and other credits for the connection.
    """
    env_path = Path(os.getcwd()) / "snowflake_secrets.env"
    load_dotenv(env_path, override=True)

    private_key_str = os.getenv("PRIVATE_KEY")

    # Extract the header and footer
    header = "-----BEGIN PRIVATE KEY-----"
    footer = "-----END PRIVATE KEY-----"
    key_body = private_key_str.replace(header, "").replace(footer, "").strip()

    # Insert line breaks every 64 characters
    key_body_wrapped = "\n".join(textwrap.wrap(key_body, 64))
    private_key_pem = f"{header}\n{key_body_wrapped}\n{footer}".encode()

    private_key = serialization.load_pem_private_key(
        private_key_pem,
        password=None
    )

    private_key_der = private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )

    creds = {
        "user": os.environ.get("USER"),
        "role": os.environ.get("ROLE"),
        "private_key": private_key_der,
        "warehouse": os.environ.get("WAREHOUSE"),
        "account":os.environ.get("ACCOUNT"),
        "password":os.environ.get("PASSWORD")
    }
    return Snowflake(creds)


def load_sql(file_name: str):
    """
    Takes file name and goes into the queries folder to return the file
    as text.
    """
    current_dir = Path(os.getcwd())
    path = current_dir / 'queries' / file_name
    return path.read_text(encoding='utf-8')


def query_dates(_sf) -> pd.DataFrame:
    """
    Queries latest dates among all the specified charts.
    Returns a dataframe without a custom ID.
    """
    sql = load_sql('query_dates.sql')
    return _sf.query(sql)


def create_dsp_chart_weighted_market_share_historicals_table(_sf) -> pd.DataFrame:
    """
    Creates dsp_chart_weighted_market_share_historicals table
    using query in file populate_dsp_chart_weighted_market_share_historicals.sql
    Returns None.
    """
    cs = _sf.conn.cursor()
    sql = load_sql('create_dsp_chart_weighted_market_share_historicals_table.sql')
    cs.execute(sql)


def populate_dsp_chart_weighted_market_share_historicals(_sf) -> pd.DataFrame:
    """
    Populates dsp_chart_weighted_market_share_historicals table
    using query in file populate_dsp_chart_weighted_market_share_historicals.sql
    Returns None.
    """
    cs = _sf.conn.cursor()
    sql = load_sql('populate_dsp_chart_weighted_market_share_historicals.sql')
    cs.execute(sql)


def query_us_spotify_charts(_sf) -> pd.DataFrame:
    sql = load_sql('query_us_spotify_charts.sql')
    return _sf.query(sql)


def query_global_spotify_charts(_sf) -> pd.DataFrame:
    sql = load_sql('query_global_spotify_charts.sql')
    return _sf.query(sql)


def query_us_apple_charts(_sf) -> pd.DataFrame:
    sql = load_sql('query_us_apple_music_charts.sql')
    return _sf.query(sql)


def query_us_youtube_music_videos_charts(_sf) -> pd.DataFrame:
    sql = load_sql('query_us_youtube_music_video_charts.sql')
    return _sf.query(sql)


def query_dsp_chart_weighted_market_share_historicals(_sf, days_back) -> pd.DataFrame:
    sql =  load_sql('query_dsp_chart_weighted_market_share_historicals.sql').replace('{num_days}', str(days_back))
    return _sf.query(sql)


def get_charts(sf) -> dict:
    """
    Takes in Snowflake connection to run chart queries.
    Returns a dictionary of Dataframes with chart data.
    """
    us_spotify_df = query_us_spotify_charts(sf)
    global_spotify_df = query_global_spotify_charts(sf)
    apple_df = query_us_apple_charts(sf)

    return {
        'us_spotify':us_spotify_df,
        'global_spotify':global_spotify_df,
        'apple':apple_df,
    }


def get_amg_charts(charts: dict) -> tuple:
    """
    Takes in a dictionary of chart dataframes.
    Returns a tuple of Chart objects.
    AMG Roster singles only.
    """
    def query_amg(df) -> pd.DataFrame:
        """
        Filters dataframe for AMG artists only
        """
        # Drop columns not needed visually at the end
        cols_to_drop = [col for col in COLUMNS_TO_DROP if col in df.columns]

        # Remove invalid ISRCs
        amg_df = df[~df['INVALID_AMG_ISRC']]

        # Remove non-AMG titles
        lower_target_labels_concat = '|'.join(LOWER_TARGET_LABELS) # Concat lower target labels for 'ILIKE' effect

        mask = (
            amg_df['LABEL_MAIN'].isin(UPPER_TARGET_LABELS)
            | (
                amg_df['LABEL_LOWER_LEVEL'].str.contains(
                    lower_target_labels_concat, case=False, na=False
                )
                & amg_df['LABEL_MAIN'].isna()
            )
        )

        amg_df = amg_df[mask]
        amg_df = amg_df.drop(columns=cols_to_drop)
        return amg_df
    
    us_spotify_amg_only = Chart(DAILY_US_SPOTIFY_AMG_WATCH, query_amg(charts['us_spotify']))
    global_spotify_amg_only = Chart(DAILY_GLOBAL_SPOTIFY_AMG_WATCH, query_amg(charts['global_spotify']))
    us_apple_amg_only = Chart(DAILY_US_APPLE_AMG_WATCH, query_amg(charts['apple']))
    # us_youtube_mvs_amg_only = query_us_youtube_music_videos_chart_amg_only(sf)
    
    return us_spotify_amg_only,\
           global_spotify_amg_only,\
           us_apple_amg_only


def get_gainer_charts(charts) -> tuple:
    """
    Takes in a snowflake connection to run chart queries.
    Returns a tuple of Chart objects.
    Big market gainers only.
    """
    def query_gainers(df) -> pd.DataFrame:
        # Drop columns not needed visually at the end
        cols_to_drop = [col for col in COLUMNS_TO_DROP if col in df.columns]

        chart_df = df[df['LP_RANK'] != 0]
        chart_df = df[df['TP_RANK'] > 5]
        chart_df = chart_df[(1 - chart_df['TP_RANK'] / chart_df['LP_RANK']) >= 0.2]
        chart_df = chart_df.drop(columns=cols_to_drop)
        return chart_df
    
    def query_top_5(df) -> pd.DataFrame:
        # Drop columns not needed visually at the end
        cols_to_drop = [col for col in COLUMNS_TO_DROP if col in df.columns]
        
        chart_df = df[df['TP_RANK'] <= 5]
        chart_df = chart_df.drop(columns=cols_to_drop)
        return chart_df
    
    us_spotify = charts['us_spotify']
    global_spotify = charts['global_spotify']
    apple = charts['apple']
    
    us_spotify_top5 = Chart(DAILY_US_SPOTIFY_MARKET_WATCH_TOP5, query_top_5(us_spotify))
    us_spotify_gainers_only = Chart(DAILY_US_SPOTIFY_MARKET_WATCH, query_gainers(us_spotify))

    global_spotify_top5 = Chart(DAILY_GLOBAL_SPOTIFY_MARKET_WATCH_TOP5, query_top_5(global_spotify))
    global_spotify_gainers_only = Chart(DAILY_GLOBAL_SPOTIFY_MARKET_WATCH, query_gainers(global_spotify))

    us_apple_top5 = Chart(DAILY_US_APPLE_MARKET_WATCH_TOP5, query_top_5(apple))
    us_apple_gainers_only = Chart(DAILY_US_APPLE_MARKET_WATCH, query_gainers(apple))
    # us_youtube_mvs_top5 = query_us_youtube_music_videos_chart_top5(sf)
    # us_youtube_mvs_gainers_only = query_us_youtube_music_videos_chart_gainers_only(sf)
    
    return us_spotify_top5,\
        us_spotify_gainers_only,\
        global_spotify_top5,\
        global_spotify_gainers_only,\
        us_apple_top5,\
        us_apple_gainers_only
