import os
import json
import query_charts
from mail_sender import send_mail 
from datetime import datetime

DATE_KEYS = ['Spotify Date', 'Apple Date'] # Keys searched in metadata file.

def verify_file():
    """
    Checks for a file named program_metadata.json in current working directory.
    Verifies that there are latest chart dates for each chart type in a specified
    format.
    Will create the file as intended with the latest chart dates being the day prior
    if conditions are not met.
    Returns metadata path.
    """
    print('Verifying file contents.')
    metadata_path = os.path.join(os.getcwd(), 'program_metadata.json')
    now = datetime.now()
    current_date = now.strftime("%Y-%m-%d")

    if os.path.exists(metadata_path):
        with open(metadata_path, 'r') as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                print('File exists but is corrupted or empty. Starting fresh.')
                data = {}
    else:
        print('Specified metadata file does not exist, will create a new one before saving...')
        data = {}

    # Fill missing keys
    updated = False
    for key in DATE_KEYS:
        if key not in data:
            data[key] = current_date
            updated = True
            print(f'Will add missing key: {key}')

    # Save back if updated
    if updated:
        print('Saving updated keys in file...')
        with open(metadata_path, 'w') as f:
            json.dump(data, f, indent=4)
    else:
        print('Nothing to update inside the file!')

    print('Finished file verification.')

    return metadata_path


def verify_send_mail(file_path, sf) -> bool:
    """
    Takes in metadata file path and Snowflake connection and verifies whether the emails
    should be sent depending on the date of the chart data.
    Returns True if the file should be ran or False if not.
    """
    print('Determining whether to send mail...')
    with open(file_path, 'r') as f:
        print('Opened metadata file.')
        data = json.load(f)
        dates_df = query_charts.query_dates(sf)

        def to_date(date_str):
            try:
                return datetime.strptime(date_str, "%Y-%m-%d").date()
            except Exception:
                return datetime.min.date()  # Forces update using lowest datetime value

        def update_time_period(spotify, apple):
                """
                Updates the time period within the json file to the specified
                timeframe.
                """
                print('Updating time periods...')
                try:
                    data['Spotify Date'] = spotify.strftime("%Y-%m-%d")
                    data['Apple Date'] = apple.strftime("%Y-%m-%d")
                    with open(file_path, 'w') as f:
                        json.dump(data, f, indent=4)
                    print('Time periods updated!')
                except Exception:
                    print('Time periods failed to be updated.')

        spotify_ready = False
        apple_ready = False

        latest_spotify_date = dates_df['CURRENT_SPOTIFY_DATE'].max()
        latest_apple_date = dates_df['CURRENT_APPLE_DATE'].max()

        stored_spotify = to_date(data.get('Spotify Date'))
        stored_apple = to_date(data.get('Apple Date'))
        
        if stored_spotify < latest_spotify_date:
            print('Spotify update detected.')
            spotify_ready = True
        if stored_apple < latest_apple_date:
            print('Apple update detected.')
            apple_ready = True
        
        if all([spotify_ready, apple_ready]): # YouTube readiness was removed from keeping the chart waiting.
            print('All charts are ready.')
            update_time_period(latest_spotify_date,
                               latest_apple_date)
            return True
        else:
            if not spotify_ready:
                print('Still waiting for Spotify.')
            if not apple_ready:
                print('Still waiting for Apple.')
            return False


def main():
    with query_charts.get_snowflake_connection() as sf:
        f = verify_file()
        if verify_send_mail(f, sf):
            # Create table if not created, can be commented out after first run
            # query_charts.create_dsp_chart_weighted_market_share_historicals_table(sf)
            # update market share historicals before getting charts
            query_charts.populate_dsp_chart_weighted_market_share_historicals(sf)
            print('Populated market share historicals, now querying charts...')
            charts = query_charts.get_charts(sf)
            print('Charts queried!')

            market_days = [1, 7, 28, 90] # days to check market share for
            marketshare_dict = {} # store market share DataFrames
            for day in market_days:
                df = query_charts.query_dsp_chart_weighted_market_share_historicals(sf, day - 1)
                # Subtract one from day since the query asks for the dates between rows
                marketshare_dict[day] = df
            
            list_of_charts = [query_charts.get_amg_charts(charts),
                              query_charts.get_gainer_charts(charts)]
            send_mail(list_of_charts, marketshare_dict)
        else:
            print('No mail to send.')


if __name__ == '__main__':
    print('Starting chart monitor.')
    try:
        main()
    except Exception as e:
        if hasattr(e, 'body'):
            print(f"SendGrid error body: {e.body}")
        if hasattr(e, 'status_code'):
            print(f"SendGrid status code: {e.status_code}")
        print(f"Full exception: {repr(e)}")
