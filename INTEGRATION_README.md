# Snipe-IT to Zammad Integration

This integration automatically creates Zammad tickets for assets that are due for audit in Snipe-IT.

## Features

- Automatically checks Snipe-IT for assets due or overdue for audit
- Creates detailed tickets in Zammad with asset information
- Prevents duplicate tickets by checking for existing tickets
- Includes asset details like location, assigned user, model, etc.
- Provides direct links to assets in Snipe-IT

## Prerequisites

1. **Snipe-IT** running locally at `http://localhost:8080`
2. **Zammad** running locally at `http://localhost:8081`
3. **Python 3.6+** installed
4. **API tokens** for both Snipe-IT and Zammad

## Setup Instructions

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Generate Snipe-IT API Token

1. Open Snipe-IT in your browser: http://localhost:8080
2. Log in as an admin user
3. Go to Account → Manage API Keys: http://localhost:8080/account/api
4. Click "Create" to generate a new API token
5. Give it a name like "Zammad Integration"
6. Copy the generated token

### 3. Generate Zammad API Token

1. Open Zammad in your browser: http://localhost:8081
2. Complete the initial setup if this is a fresh installation
3. Log in as an admin user
4. Go to Admin → Channels → API
5. Enable the API if not already enabled
6. Create a new API token or use an existing one

### 4. Configure the Integration

1. Copy the example configuration file:
   ```bash
   cp integration.env.example integration.env
   ```

2. Edit `integration.env` and fill in your actual values:
   ```
   SNIPE_IT_URL=http://localhost:8080
   SNIPE_IT_API_TOKEN=your_actual_snipe_it_token
   ZAMMAD_URL=http://localhost:8081
   ZAMMAD_API_TOKEN=your_actual_zammad_token
   ```

### 5. Test the Integration

Run the script manually to test:

```bash
python snipe_zammad_integration.py
```

The script will:
- Connect to both Snipe-IT and Zammad
- Check for assets due for audit
- Create tickets for any assets found
- Report the results

## Automation

To run this integration automatically, you can set up a scheduled task:

### Windows (Task Scheduler)
1. Open Task Scheduler
2. Create a new task
3. Set it to run daily or at your preferred interval
4. Set the action to run: `python C:\path\to\snipe_zammad_integration.py`

### Linux/macOS (Cron)
Add to your crontab:
```bash
# Run daily at 9 AM
0 9 * * * cd /path/to/integration && python snipe_zammad_integration.py
```

## Ticket Format

The integration creates tickets with the following information:

- **Title**: "Asset Audit Required: [Asset Tag] - [Asset Name]"
- **Body**: Detailed asset information including:
  - Asset tag and name
  - Model and serial number
  - Current location
  - Assigned user
  - Last and next audit dates
  - Direct link to the asset in Snipe-IT
  - Audit checklist

## Troubleshooting

### Common Issues

1. **"Missing required environment variables"**
   - Make sure you've created the `integration.env` file
   - Verify all required variables are set

2. **"Error connecting to Snipe-IT/Zammad"**
   - Check that the services are running
   - Verify the URLs are correct
   - Test the API tokens manually

3. **"No assets found due for audit"**
   - Check that you have assets in Snipe-IT with audit dates set
   - Verify the audit settings in Snipe-IT

### Testing API Connections

Test Snipe-IT API:
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" http://localhost:8080/api/v1/hardware
```

Test Zammad API:
```bash
curl -H "Authorization: Token token=YOUR_TOKEN" http://localhost:8081/api/v1/tickets
```

## Configuration Options

You can modify the script to customize:

- Ticket priority (default: "2 normal")
- Ticket group (default: "IT")
- Customer email for tickets
- Ticket content and format

## Security Notes

- Keep your API tokens secure
- Don't commit the `integration.env` file to version control
- Consider using environment variables in production
- Regularly rotate API tokens

## Support

If you encounter issues:

1. Check the script output for error messages
2. Verify API connectivity manually
3. Check Snipe-IT and Zammad logs
4. Ensure both services are properly configured
