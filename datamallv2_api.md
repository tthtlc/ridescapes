
The **LTA DataMall V2 “Account Key”** is the API key LTA issues to registered DataMall subscribers so they can call its dynamic (real-time) APIs. It is not a public value; you must request it through LTA’s DataMall request link and keep it confidential. [datamall.lta.gov](https://datamall.lta.gov.sg/content/datamall/en.html)

## What it is

- LTA’s dynamic datasets—such as bus arrivals, traffic images, road works, taxi stands, and car-park availability—are served through APIs that require an `AccountKey`. [datamall.lta.gov](https://datamall.lta.gov.sg/content/datamall/en.html)
- The current authentication model uses **only the `AccountKey` HTTP header**; older LTA documentation may mention additional headers, but the official guide says authentication now requires only the Account Key. [datamall.lta.gov](https://datamall.lta.gov.sg/content/dam/datamall/datasets/LTA_DataMall_API_User_Guide.pdf)
- “V2” generally refers to the newer DataMall API endpoint/version family, e.g. `https://datamall2.mytransport.sg/ltaodataservice/...`, rather than a separate type of key. [datamall.lta.gov](https://datamall.lta.gov.sg/content/dam/datamall/datasets/LTA_DataMall_API_User_Guide.pdf)

## How to get one

1. Go to the official LTA DataMall site: [https://datamall.lta.gov.sg/content/datamall/en.html](https://datamall.lta.gov.sg/content/datamall/en.html)  
2. Under **Dynamic Data**, use the **request link** for instant access. [datamall.lta.gov](https://datamall.lta.gov.sg/content/datamall/en.html)
3. Register/submit the request using your email address.
4. LTA issues the Account Key to that registered subscriber.
5. Store it securely and send it as a request header on every API call.

## How to use it

Send the key in the `AccountKey` header, with `Accept: application/json`:

```bash
curl -X GET "https://datamall2.mytransport.sg/ltaodataservice/BusArrivalv2?BusStopCode=12345" \
  -H "AccountKey: YOUR_ACCOUNT_KEY" \
  -H "Accept: application/json"
```

The official API guide identifies `https://datamall2.mytransport.sg/ltaodataservice/` as the DataMall service base and shows the Account Key being supplied under request headers. [datamall.lta.gov](https://datamall.lta.gov.sg/content/dam/datamall/datasets/LTA_DataMall_API_User_Guide.pdf)

## Important rules

| Topic | What LTA specifies |
|---|---|
| Confidentiality | You must keep issued access-control credentials secure and confidential.  [datamall.lta.gov](https://datamall.lta.gov.sg/content/datamall/en/api-terms-of-service.html) |
| Usage limit | You may call APIs up to 10 million times per day; exceeding it can lead to suspension or termination without warning.  [datamall.lta.gov](https://datamall.lta.gov.sg/content/datamall/en/api-terms-of-service.html) |
| Identity | Do not misrepresent or mask your API client’s identity.  [datamall.lta.gov](https://datamall.lta.gov.sg/content/datamall/en/api-terms-of-service.html) |
| Data licence | Dataset use is governed by the Singapore Open Data Licence and LTA’s API Terms of Service.  [datamall.lta.gov](https://datamall.lta.gov.sg/content/datamall/en.html) |
| Changes | LTA can amend, remove, or reinstate API methods and limits at any time.  [datamall.lta.gov](https://datamall.lta.gov.sg/content/datamall/en/api-terms-of-service.html) |

## Security practice

Do **not** paste a real Account Key into public code, screenshots, notebooks, client-side web apps, or Git repositories. For a Python project, load it from an environment variable:

```python
import os

account_key = os.environ["LTA_DATAMALL_ACCOUNT_KEY"]
headers = {
    "AccountKey": account_key,
    "Accept": "application/json",
}
```

If you meant that you already have an Account Key but are getting an authentication error, share the **non-sensitive error response** and the endpoint you are calling—do not share the key itself—and I can help troubleshoot it.
