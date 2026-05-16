def main():
	
    import requests
    from datetime import datetime #for Challenge D
	
    #region fetch API
    API_URL = "https://my.api.mockaroo.com/ironclad/cmdb.json"

    # Got help from Gemini, to define the headers dictionary with your API Key
    headers = {
        "X-API-Key": "cf7bbbd0"
    }

    # #original code
    # response = requests.get(API_URL, headers=headers, timeout=10)
    # print("Status code: ", response.status_code)

    #Challenge A code
    try:
        response = requests.get(API_URL, headers=headers, timeout=10)
        response.raise_for_status() #from Requests library
        data = response.json()
        print("Status code: ", response.status_code)
    except requests.exceptions.Timeout: #408 or 504 usually
         print("Error: the request has timed out. Check your internet connection.")
         raise SystemExit
    except requests.exceptions.HTTPError as err: #400-499 with exceptions
        status_code = err.response.status_code
        print(f"HTTP Error {status_code}: The server returned a(n) {err.response.reason} error.")
        #Because I wanted the end user to have more detail about the errors that come back.
        raise SystemExit
    except requests.exceptions.RequestException as e: #500-599 with exceptions
        print(f"A serious network error occurred: {e}")
        raise SystemExit
    except ValueError:
        print("Error: The response was not valid JSON.")
        raise SystemExit 

	#endregion
	
    #region API check
    #Checks that the API was fetched successfully.
    if response.status_code != 200:
          print("Request failed: ", response.status_code)
          print("Response preview: ", response.text[:200])
          raise SystemExit
    #endregion
    
    #region parse and inspect
    data = response.json()
    print("Type of data: ", type(data))

    if isinstance(data, list) and data:
          print("Number of assets: ", len(data))
          print("Fields available: ", list(data[0].keys()))
          print("First asset preview: ", data[0])
    else:
          print("Unexpected JSON structure. Expected a list of assets.")
          raise SystemExit
    #endregion
	
    #region Asset class
    class Asset:
        def __init__(self, raw: dict):
            self.raw = raw
            self.asset_id = raw.get("asset_id")
            self.hostname = raw.get("hostname", "unknown")
            self.asset_type = raw.get("asset_type", "unknown")
            self.os = raw.get("os", "unknown")
            self.environment = raw.get("environment", "unknown")
            self.owner_team = raw.get("owner_team", "unknown")
            self.internet_exposed = bool(raw.get("internet_exposed", False))
            self.criticality = raw.get("criticality", "low")
            self.last_seen = raw.get("last_seen", "unknown")

        def risk_level(self) -> str:
            crit_high = str(self.criticality).lower() == "high"
            if self.internet_exposed and crit_high:
                return "HIGH"
            #HIGH if internet_exposed AND criticality is high
            if self.internet_exposed or crit_high:
                return "MEDIUM"
            #MEDIUM if internet_exposed OR criticality is high
            return "LOW"
            #LOW otherwise

        def __str__(self) -> str:
            return (f"{self.hostname} ({self.asset_type}, {self.os}, {self.environment}) "
                f"owner={self.owner_team} exposed={self.internet_exposed} "
                f"crit={self.criticality} last_seen={self.last_seen} risk={self.risk_level()}")
        
        #for Challenge D
        def days_since_seen(self) -> int:
            if self.last_seen == "unknown":
                return 999 # Treating unknown as very old
            try:
                last_date = datetime.strptime(self.last_seen, "%m/%d/%Y")
                aida_ni = datetime.now() - last_date #A temporary placeholder for the difference
                return aida_ni.days
            except ValueError:
                return 999
    #endregion

    #region convert JSON into Assets
    assets = []
    for record in data:
        assets.append(Asset(record))
        
    print("\nFirst asset object:")
    print(assets[0] if assets else "No assets")

    #endregion

    #region Summary

    #by environment
    env_counts = {}
    for a in assets:
         env = a.environment
         env_counts[env] = env_counts.get(env, 0) + 1

    print("\n=== Assets by Environment ===")
    for env, count in env_counts.items():
        print(env, count)

    #by risk level
    risk_counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for a in assets:
        risk_counts[a.risk_level()] += 1

    print("\n=== Assets by Risk Level ===")
    for k, v in risk_counts.items():
        print(k, v)
    
    #by exposure
    exposed = [a for a in assets if a.internet_exposed]

    print("\n=== Internet-Exposed Assets ===")
    for a in exposed:
        print(f"{a.hostname} | owner={a.owner_team} | crit={a.criticality} | env={a.environment}")

    #high priority review - Challenge B
    high_priority = [
        a for a in assets
        if a.environment == "prod" and (a.internet_exposed or a.criticality.lower() == "high")
    ]

    #Top 3 - Challenge C
    high_risk_teams = {}

    for a in assets:
        if a.risk_level() == "HIGH":
            team = a.owner_team
            high_risk_teams[team] = high_risk_teams.get(team, 0) + 1

    sorted_teams = sorted(high_risk_teams.items(), key=lambda item: item[1], reverse=True)
    top_3_teams = sorted_teams[:3]
    #Gemini helped here. The key=lambda item: item[1] line tells Python: "When you sort these pairs, look at the number (the count), not the team name."

    print(f"\n=== High Priority Review (Prod + Exposed/Critical) [{len(high_priority)}] ===") #Challenge B
    for a in high_priority:
        print(f"REVIEW: {a.hostname} | owner={a.owner_team} | env={a.environment}")

    print("\n=== Top 3 Owner Teams (High Risk Assets) ===") #Challenge C
    for team, count in top_3_teams: 
        print(f"{team}: {count} high-risk assets")

    #Age - Challenge D
    stale_assets = [a for a in assets if a.days_since_seen() >= 30]

    print(f"\n=== Stale Assets (30+ Days) [{len(stale_assets)}] ===")
    for a in stale_assets:
        print(f"STALE: {a.hostname} | last seen: {a.days_since_seen()} days ago")

    #endregion

    #region file output

    with open("cmdb_summary.txt", "w", encoding="utf-8") as out:
        out.write("Ironclad CMDB API Audit Report\n")
        out.write("==============================\n")
        out.write(f"URL: {API_URL}\n")
        out.write(f"Status: {response.status_code}\n")
        out.write(f"Total assets: {len(assets)}\n\n")

        out.write("=== Assets by Environment: ===\n")
        for env, count in env_counts.items():
            out.write(f"- {env}: {count}\n")

        out.write("\n=== Assets by Risk Level: ===\n")
        for level, count in risk_counts.items():
            out.write(f"- {level}: {count}\n")

        out.write("\n=== Internet-Exposed Assets: ===\n")
        for a in exposed:
            out.write(f"- {a.hostname} | owner={a.owner_team} | crit={a.criticality} | env={a.environment}\n")

        out.write(f"\n=== High Priority Review (Prod + Exposed/Critical) [{len(high_priority)}]: ===\n") #Challenge B
        for a in high_priority:
            out.write(f"- {a.hostname} | owner={a.owner_team} | env={a.environment}\n")

        out.write("\n=== Top 3 Owner Teams (High Risk Assets): ===\n") #Challenge C
        if top_3_teams:
            for team, count in top_3_teams:
                out.write(f"- {team}: {count}\n")
        else:
            out.write("- No high-risk assets found.\n")

        out.write(f"\n=== Stale Assets (Not seen in 30+ days) [{len(stale_assets)}]: ===\n") #Challenge D
        for a in stale_assets:
            out.write(f"- {a.hostname} | {a.days_since_seen()} days ago\n")

    print("\nWrote report to cmdb_summary.txt.")

    #endregion

if __name__ == '__main__':
	main()