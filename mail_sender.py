import os
import pandas as pd
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import sendgrid
from sendgrid.helpers.mail import Mail, Email, To, Content, Cc
from query_charts import query_dsp_chart_weighted_market_share_historicals

ENV_PATH = Path(os.getcwd()) / 'gmail_secrets.env' # Path to env file with gmail secrets
CC_LIST = [
]

BYLINE = """
📊 Daily Atlantic Music Group chart report.
⭐ New peaks highlighted in gold and positive movement streaks of 4+ in green.
📜 Historical data for peaks/weeks starts August 2019 for Apple.
For any questions about this tool, please reach out to avinav.shrestha-consultant@atlanticrecords.com or john.sloneker@atlanticrecords.com! 😊
"""

SUMMARY_SECTION_TITLE = 'AMG Chart Share (positionally-weighted)'
FIRST_SECTION_TITLE = 'AMG Chart Watch'
SECOND_SECTION_TITLE = 'Chart Market Watch'

CHART_TITLES = {
    1: "Spotify Daily (US)",
    2: "Spotify Top Movers (US)",
    3: "Spotify Daily (Global)",
    4: "Spotify Top Movers (Global)",
    5: "Apple Music Daily (US)",
    6: "Apple Music Top Movers (US)",
    7: "YouTube Music Videos Daily (US)",
    8: "YouTube Music Videos Top Movers (US)",
    9: "YouTube Music Videos Daily (Global)",
    10: "YouTube Music Videos Top Movers (Global)",
    11: "Spotify Top-5 (US)",
    12: "Spotify Top-5 (Global)",
    13: "Apple Music Top-5 (US)",
    14: "YouTube Top-5 (US)",
    15: "YouTube Top-5 (Global)",
}


class GmailListError(Exception):
    """
    Custom Gmail list building error.
    """
    pass


class GmailSendError(Exception):
    """
    Custom Gmail send error.
    """
    pass


def get_mailing_list() -> list:
    """
    Reads mailing_list.txt in local directory and returns each user individually.
    """
    try:
        txt_path = os.path.join(os.getcwd(), 'mailing_list.txt')
        with open(txt_path, 'r') as f:
            recipients = [line.strip() for line in f.readlines() if line.strip()]
        if not recipients:
            print('Recipients list is currently empty.')
        else:
            print('Recipients list built!')
        return recipients
    except Exception as e:
        raise GmailListError(e)


def build_chart_body(df, id) -> str:
    """
    Takes in chart dataframe and chart id.
    Builds body of chart message with styling.
    Returns hmtl string.
    """
    df_display = df.copy() # Copy of dataframe for displaying

    # Adjust data formatting
    df_display['P_DAY'] = pd.to_datetime(df_display['P_DAY'])
    rank_cols = ['TP_RANK', 'LP_PEAK_RANK', 'LP_RANK', 'RANK_CHG']
    for col in rank_cols:
        if col in df.columns:
            df_display[col] = pd.to_numeric(df[col], errors='coerce')

    chart_date = df_display['P_DAY'].max()
    caption = f"{CHART_TITLES[id]}: {chart_date.strftime('%A, %B %d').lstrip('0').replace(' 0', ' ')}" # Caption for chart

    # Rename dataframe columns
    rename_map = {
            'TRACK':'Track',
            'ARTIST':'Artist(s)',
            'NUM_STREAMS':'Play Count',
            'STREAM_PERCENT_CHG':'% Chg',
            'TP_RANK':'Rank',
            'RANK_CHG':'Movement',
            'CHG_STREAK':'Movement Streak',
            'DAYS_CHARTING': 'Days On Chart',
            'LABEL': 'Label(s)',
            'LP_PEAK_RANK': 'LP Peak Rank'
            }
    
    df_display.rename(columns=rename_map, inplace=True)

    # Adjust ordering of columns and which are displayed
    df_order = ['Artist(s)', 'Track', 'Rank', 'Movement', 'Movement Streak', 'LP Peak Rank',
                'Days On Chart', 'Play Count', '% Chg', 'Label(s)']

    df_display = df_display[[col for col in df_order if col in df_display.columns]]

    # Create html formatting for the email.
    html = (f'<div style="color: #000000; font-family: Arial, sans-serif; font-size: 16px;'
            f'font-weight: normal; margin-bottom: 8px">{caption}</div>')
    html += '<table style="width: 100%; border-collapse: collapse; font-family: Arial, sans-serif;">'
    html += '<tr>'
    for col in df_display.columns:
        if 'LP Peak Rank' not in col:
            if 'Track' in col or 'Artist(s)' in col:
                html += (f'<th style="border: 1px solid #dee2e6; background-color: #212529;'
                        f'color: white; padding: 8px; text-align: left; font-size: 14px">'
                        f'{col}</th>')
            else:
                html += (f'<th style="border: 1px solid #dee2e6; background-color: #212529;'
                        f'color: white; padding: 8px; text-align: center; font-size: 14px">'
                        f'{col}</th>')
    html += '</tr>'

    # Iterate through rows and adjust for displaying
    for index, (_, row) in enumerate(df_display.iterrows()):
        row_style = 'background-color: #f2f2f2;' if index % 2 == 1 else ''
        html += f'<tr style="{row_style}">'

        for col in df_display.columns:

            # Ignore LP Peak Rank for display
            if col == 'LP Peak Rank':
                continue

            val = row[col]
            style = 'border: 1px solid #dee2e6; padding: 8px; text-align: center; color: black;'
            if col in ['Track', 'Artist(s)']:
                style = style.replace('text-align: center;', 'text-align: left;')

            # Add bolded font to ranks and highlight if new peak
            try:
                if col == 'Rank':
                    style += ' font-weight: bold;'
                    if pd.notna(row['Rank']) and pd.notna(row['LP Peak Rank']) and row['Rank'] \
                    < row['LP Peak Rank']:
                        style += ' font-weight: bold; background-color: #FFD700;'
            except:
                pass
            
            # Colors for gains, decreases, and no change in position and % change
            if col in ['Movement', '% Chg'] and pd.notna(val):
                try:
                    if int(round(float(val))) > 0:
                        style += ' color: #28a745;'
                    elif int(round(float(val))) < 0:
                        style += ' color: #dc3545;'
                    else:
                        style += ' color: black;'
                except:
                    pass
            # Highlights for debuts and re-entries
            elif col == 'Movement' and pd.isna(val):
                try:
                    if row['Days On Chart'] == 1:
                        style += ' font-weight: bold; color: black; background-color: #28a745;'
                    else:
                        style += ' font-weight: bold; color: black; background-color: #3170d6;'
                except:
                    pass
            
            # Highlights for streaks of 4+ days
            if col == 'Movement Streak' and pd.notna(val):
                try:
                    if float(val) >= 4 and float(row['Movement']) > 0:
                        style += ' font-weight: bold; color: black; background-color: #88E788;'
                except:
                    pass

            # Adjust movement display to have '=' when not moving, '+' when gaining,
            # '-' when losing, and distinguish debut/re-entries.
            if col == 'Movement' and pd.notna(val):
                try:
                    if float(val) == 0:
                        val = '='
                    elif float(val) > 0:
                        val = f'+{int(float(val))}'
                    else:
                        val = f'{int(float(val))}'
                except:
                    pass
            elif col == 'Movement':
                try:
                    if row['Days On Chart'] == 1:
                        val = 'Debut Entry'
                    else:
                        val = 'Re-Entry'
                except:
                    pass
            
            # Add commas for every thousands place on play count and days on chart columns
            if col in ['Play Count', 'Days On Chart'] and pd.notna(val):
                try:
                    val = f"{int(val):,}"
                except:
                    pass
            
            # Add percent symbol to percent change column values
            if col == '% Chg' and pd.notna(val):
                try:
                    val = int(round(float(val)))
                    val = f'{val}%'
                except:
                    pass
            
            display_val = val if pd.notna(val) else "-"

            html += f'<td style="{style}">{display_val}</td>'
        html += '</tr>'
    
    html += '</table>'
    return html


def build_market_share_body(marketshare_dict) -> str:
    """
    Returns a html string.
    """
    headers = {
        1: 'Today',
        7: 'Past 7 Days',
        28: 'Past 28 Days',
        90: 'Past 3 Months'
    }

    # Maps ID number from CHART_TITLES  to Query Title
    query_chart_map = {
        1: 'US_SPOTIFY',
        3: 'GLOBAL_SPOTIFY',
        5: 'APPLE'
    }

    # Insert headers
    html = '<table style="width: 100%; border-collapse: collapse; font-family: Arial, sans-serif;">'
    html += '<tr>'
    html += (f'<th style="border: 1px solid #dee2e6; background-color: #212529;'
                f'color: white; padding: 8px; text-align: left; font-size: 14px; font-weight: bold">'
                f'AMG Chart Share (position-weighted)</th>')
    
    for day in marketshare_dict.keys():
        header = headers[day]
        html += (f'<th style="border: 1px solid #dee2e6; background-color: #212529;'
                f'color: white; padding: 8px; text-align: center; font-size: 14px; font-weight: bold">'
                f'{header}</th>')
    html += '</tr>'

    # Insert data
    for index, (chart_id, query_title) in enumerate(query_chart_map.items()):
        row_style = 'background-color: #f2f2f2;' if index % 2 == 1 else ''
        html += f'<tr style="{row_style}">'

        # First insert row title
        title = CHART_TITLES[chart_id]
        html += (f'<td style="border: 1px solid #dee2e6; padding: 8px; text-align: left; color: black;">'
                 f'{title}</td>')

        # Then KPIs
        for df in marketshare_dict.values():
            data = round(df[query_title].iloc[-1] * 100, 1)
            html += (f'<td style="border: 1px solid #dee2e6; padding: 8px; text-align: center; color: black;">'
                     f'{data}%</td>')

        html += '</tr>'
    html += '</table>'

    return html


def add_buffer():
    """
    Returns invisible buffer between sections to bypass Gmail clipping as a HTML string.
    """
    buffer = f'<div style="display:none">{datetime.now().timestamp()}</div>'
    return buffer


def send_mail(list_of_charts: list, marketshare_dict: dict) -> None:
    """
    Takes in list of charts and marketshare to send emails out to the recipients
    of the mailing list and Chart objects with an id, dataframe, and name.
    Formats the mail in html using build_chart_body, gets connection to sendgrid,
    then sends the mail via sendgrid. Returns None.
    """
    # AMG roster passed in first in mail handler, market watch second
    amg_roster = list_of_charts[0]
    market_watch = list_of_charts[1]

    now = datetime.now()
    current_time = now.strftime("%B %d, %Y")

    full_html_body = "<html><body style='font-family: Arial, sans-serif;'>"
    full_text_body = ""

    # Add byline at the top of the email

    html_fix = BYLINE.strip().replace('\n','<br>')

    full_html_body += (f'<h3 style="color: #000000; font-family: Arial, sans-serif; font-size: 14px;'
        f'font-weight: normal;">{html_fix}</h3>')

    full_html_body += add_buffer()
    
    # Add title to Summary section

    full_html_body += (f'<h3 style="color: #000000; font-family: Arial, sans-serif; font-size: 18px;'
        f'font-weight: normal; text-decoration: underline;">{SUMMARY_SECTION_TITLE}</h3>')
    
    full_html_body += build_market_share_body(marketshare_dict)

    full_html_body += '<br>'
    full_html_body += add_buffer()
    
    # Add title to AMG Chart Watch section
    full_html_body += (f'<h3 style="color: #000000; font-family: Arial, sans-serif; font-size: 18px;'
        f'font-weight: normal; text-decoration: underline;">{FIRST_SECTION_TITLE}</h3>')

    # Iterate through AMG roster and build html body using Chart objects.
    for chart in amg_roster:
        df = chart.get_df()
        id = chart.get_id()
        if df is None or df.empty:
            continue

        html_table = build_chart_body(df, id)
        full_html_body += html_table + "<br><br>"
        full_text_body += df.to_string() + "\n\n"
    
    full_html_body += add_buffer()

    # Add title to Chart Market Watch section
    full_html_body += (f'<h3 style="color: #000000; font-family: Arial, sans-serif; font-size: 18px;'
        f'font-weight: normal; text-decoration: underline;">{SECOND_SECTION_TITLE}</h3>')
    

    # Iterate through market watch and build html body using Chart objects.
    for chart in market_watch:
        df = chart.get_df()
        id = chart.get_id()
        if df is None or df.empty:
            print("Empty or None marketwatch dataframe received.")
            continue

        html_table = build_chart_body(df, id)
        full_html_body += html_table + "<br><br>"
        full_text_body += df.to_string() + "\n\n"

    full_html_body += "</body></html>"
        
    load_dotenv(ENV_PATH, override=True) # Load env gmail secrets file
    
    sendgrid_api_key = os.getenv("SENDGRID_API_KEY")
    sg = sendgrid.SendGridAPIClient(sendgrid_api_key)

    sender = Email(os.getenv("SENDER"))
    mailing_list = get_mailing_list()
    subject = f"📊 Daily AMG Chart Report - {current_time}"

    recipients = [To(recipient) for recipient in mailing_list]
    cc_recipients = [Cc(recipient) for recipient in CC_LIST]

    plain_content = Content('text/plain', full_text_body)
    html_content = Content('text/html', full_html_body)
    
    message = Mail()
    message.from_email = sender
    message.subject = subject
    
    for recipient in recipients:
        message.add_to(recipient)

    for cc_recipient in cc_recipients:
        message.add_cc(cc_recipient)

    message.add_content(plain_content)
    message.add_content(html_content)
    
    response = sg.send(message)
    print(f"Email sent successfully! Status Code: {response.status_code}")
