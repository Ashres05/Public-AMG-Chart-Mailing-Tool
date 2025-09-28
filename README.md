# AMG Chart Mail Tool

### This is a public version of the Atlantic Music Group chart emailing list, which
### sends emails out to the entirety of AMG with queried KPIs. The original mailing list 
### utilizes company-specific schemas and databases that were scrubbed for public display.
### For proper production queries will have to be manually recreated.
### This version also does not report YouTube chart data.

## Setup Instructions

### 1. Install requirements.txt

### 2. Create snowflake_secrets.env file with credentials to login
### into Snowflake, generally in the format of:
### USER=USER
### ACCOUNT=ACCOUNT
### PRIVATE_KEY="-----BEGIN PRIVATE KEY-----PRIVATEKEY-----END PRIVATE KEY-----"
### WAREHOUSE=WAREHOUSE
### ROLE=ROLE
### PASSWORD=PASSWORD

### 3. Create gmail_secrets.env file with credentials for sendgrid
### in the format:
### SENDGRID_API_KEY=SENDGRID_API_KEY
### SENDER=SENDER

### 4. Create mailing_list.txt file with emails that the program will send out
### emails to, with one email per line:
### EMAIL1
### EMAIL2
### EMAIL3

### 5. **OPTIONAL** Create program_metadata.json file with specified dates
### in json format (the program will create this file if it does not exist on run):
### {
###     "Spotify Date": "2025-07-17",
###     "Apple Date": "2025-07-18",
###     "YouTube Date": "2025-07-17"
### }

### 6. Replace any desired email display information (such as CC list) in mail_sender.py
### which can be found as global variables.

### 7. Run main on mail_handler.py.
