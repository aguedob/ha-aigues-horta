# Aigües de l'Horta for Home Assistant

Custom integration for reading water-meter data and recent invoices from the Aigües de l'Horta customer portal.

## Features

- Latest available daily water consumption and cumulative meter reading.
- Latest invoice amount and payment status.
- Recent invoice details as attributes on the invoice amount sensor.
- Four-hour polling interval.

Portal data availability depends on the meter and supplier. The daily reading may lag behind real time. This integration uses the customer portal's private web endpoints, which may change without notice.

## Installation

### Manual

1. Copy `custom_components/aigues_horta` into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and search for **Aigües de l'Horta**.
4. Enter your customer-area username and password in Home Assistant.

### HACS

Add this repository as a custom integration repository in HACS. Select **Integration** as the category, download it, restart Home Assistant, then add **Aigües de l'Horta** from Devices & services.

## Entities

The integration creates sensors for the cumulative meter reading, latest daily consumption, latest invoice amount, and latest invoice status. The invoice amount sensor includes the issue date, billing period, status, and a list of recent invoices as attributes.

The cumulative reading uses Home Assistant's increasing-total water statistics, suitable for long-term statistics and the Energy dashboard.

## Privacy and security

Credentials are entered through Home Assistant's integration setup flow and stored in its config-entry storage. They are sent over HTTPS only to `www.aigueshorta.es`. No credentials or account-specific data are included in this repository.

## Troubleshooting

- If setup fails, verify that you can sign in to the Aigües de l'Horta customer portal with the same account.
- If the portal changes, the integration may need an update. Check the Home Assistant logs for errors from `custom_components.aigues_horta`.
- Invoice sensors may be unavailable temporarily while the portal is unavailable; consumption updates continue independently when possible.

## Disclaimer

This is an unofficial community integration and is not affiliated with or endorsed by Aigües de l'Horta. Use at your own risk.
