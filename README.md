# AMG Chart Mail Tool

This is a public version of the Atlantic Music Group chart emailing list, which
sends emails out to the entirety of AMG with queried KPIs. The original mailing list 
utilizes company-specific schemas and databases that were scrubbed for public display.
For proper production queries will have to be manually recreated.
This version also does not report YouTube chart data.

## Setup Instructions

### 1. Install requirements.txt

### 2. Create snowflake_secrets.env file with credentials to login into Snowflake
In the format:
USER=USER
ACCOUNT=ACCOUNT
PRIVATE_KEY="-----BEGIN PRIVATE KEY-----PRIVATEKEY-----END PRIVATE KEY-----"
WAREHOUSE=WAREHOUSE
ROLE=ROLE
PASSWORD=PASSWORD

### 3. Create gmail_secrets.env file with credentials for SendGrid
In the format:
SENDGRID_API_KEY=SENDGRID_API_KEY
SENDER=SENDER

### 4. Create mailing_list.txt file with target with one email per line

### 5. Replace any desired email display information (such as the CC list) in mail_sender.py; it's available as global variables.

### 6. Run main on mail_handler.py.
