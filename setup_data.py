"""
Setup Data Generator for MCP Agentic AI Insurance Claims System.
Generates a SQLite database with 500 realistic UK motor insurance claims,
plus text document files for each claim.

Run once: python setup_data.py
"""

import sqlite3
import random
import json
from datetime import datetime, timedelta
from pathlib import Path
from faker import Faker

fake = Faker("en_GB")
random.seed(42)
Faker.seed(42)

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data" / "claims.db"
DOCS_DIR = BASE_DIR / "data" / "documents"

# --- Constants for realistic UK motor insurance data ---

UK_CITIES = [
    "London", "Manchester", "Birmingham", "Leeds", "Glasgow", "Edinburgh",
    "Liverpool", "Bristol", "Sheffield", "Newcastle", "Nottingham", "Cardiff",
    "Belfast", "Leicester", "Southampton", "Aberdeen", "Brighton", "Oxford",
    "Cambridge", "Coventry", "Stoke-on-Trent", "Derby", "Swansea", "Dundee",
]

VEHICLE_DATA = [
    ("Ford", ["Fiesta", "Focus", "Puma", "Kuga", "Mondeo"]),
    ("Vauxhall", ["Corsa", "Astra", "Mokka", "Grandland", "Crossland"]),
    ("Volkswagen", ["Golf", "Polo", "Tiguan", "T-Roc", "Passat"]),
    ("BMW", ["1 Series", "3 Series", "X1", "X3", "5 Series"]),
    ("Audi", ["A1", "A3", "A4", "Q3", "Q5"]),
    ("Toyota", ["Yaris", "Corolla", "C-HR", "RAV4", "Aygo"]),
    ("Nissan", ["Qashqai", "Juke", "Micra", "Leaf", "X-Trail"]),
    ("Mercedes-Benz", ["A-Class", "C-Class", "GLA", "CLA", "E-Class"]),
    ("Hyundai", ["i10", "i20", "i30", "Tucson", "Kona"]),
    ("Kia", ["Picanto", "Ceed", "Sportage", "Niro", "Stonic"]),
    ("Honda", ["Civic", "Jazz", "HR-V", "CR-V"]),
    ("Peugeot", ["208", "308", "2008", "3008"]),
    ("Renault", ["Clio", "Captur", "Megane", "Kadjar"]),
    ("MINI", ["Cooper", "Countryman", "Clubman"]),
    ("Skoda", ["Fabia", "Octavia", "Karoq", "Kodiaq"]),
]

VEHICLE_TYPES = ["Hatchback", "Saloon", "SUV", "Estate", "Van"]
COLOURS = ["Black", "White", "Silver", "Blue", "Red", "Grey", "Green"]
POLICY_TYPES = ["Comprehensive", "Third Party Fire & Theft", "Third Party Only"]
INCIDENT_TYPES = [
    "Collision", "Rear-End", "Parking Damage", "Theft", "Vandalism",
    "Weather Damage", "Hit and Run", "Side Impact",
]
FAULT_STATUSES = ["At Fault", "Not At Fault", "Split Liability", "Under Investigation"]
CLAIM_STATUSES = ["Open", "Under Review", "Approved", "Rejected", "Settled", "Fraud Investigation"]
HANDLERS = [
    "Sarah Mitchell", "James Thompson", "Emma Wilson", "David Brown",
    "Rachel Taylor", "Michael Davies", "Laura Johnson", "Chris Martin",
]

INCIDENT_TEMPLATES = [
    "Vehicle was {action} at {location}. {detail}. {weather}.",
    "Claimant reports {action} on {road_type}. {detail}. {witness}.",
    "{action} occurred at approximately {time}. {detail}. {damage}.",
    "While {driving_action}, {action} happened. {detail}. {police}.",
]

ACTIONS = [
    "struck by another vehicle", "involved in a collision",
    "hit from behind at a junction", "side-swiped by a passing vehicle",
    "damaged while parked", "hit by a reversing vehicle",
    "involved in a multi-vehicle incident", "damaged by falling debris",
]
LOCATIONS = [
    "a roundabout", "a T-junction", "a car park", "a dual carriageway",
    "the M1 motorway", "a residential street", "a supermarket car park",
    "traffic lights", "a one-way street",
]
DETAILS = [
    "The other driver admitted fault at the scene",
    "No witnesses were present at the time",
    "CCTV footage may be available from nearby premises",
    "The other driver left the scene without providing details",
    "Both drivers exchanged insurance details",
    "Emergency services were called to the scene",
    "The claimant was stationary when the incident occurred",
    "Visibility was poor due to weather conditions",
]
WEATHER_CONDITIONS = [
    "Roads were dry at the time", "It was raining heavily",
    "There was ice on the road", "Conditions were foggy",
    "Weather was clear and sunny", "It was dark with street lighting",
]
DAMAGE_DESCRIPTIONS = [
    "Front bumper and headlight damaged", "Rear bumper cracked and dented",
    "Driver side door panel dented", "Windscreen cracked",
    "Both front wings damaged", "Passenger side mirror broken",
    "Rear quarter panel scraped", "Front grille and bonnet damaged",
    "Alloy wheels scratched and kerbed", "Tailgate dented",
]


def generate_incident_description():
    template = random.choice(INCIDENT_TEMPLATES)
    return template.format(
        action=random.choice(ACTIONS),
        location=random.choice(LOCATIONS),
        detail=random.choice(DETAILS),
        weather=random.choice(WEATHER_CONDITIONS),
        road_type=random.choice(["A-road", "B-road", "motorway", "residential street"]),
        witness="A witness provided a statement" if random.random() > 0.5 else "No independent witnesses",
        time=f"{random.randint(6, 22):02d}:{random.choice(['00', '15', '30', '45'])}",
        damage=random.choice(DAMAGE_DESCRIPTIONS),
        driving_action=random.choice(["turning right", "merging onto the motorway",
                                       "reversing out of a parking space", "approaching a junction",
                                       "driving through a car park"]),
        police="Police attended the scene" if random.random() > 0.6 else "Police were not called",
    )


def generate_uk_reg():
    letters1 = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=2))
    numbers = f"{random.randint(15, 74):02d}"
    letters2 = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=3))
    return f"{letters1}{numbers} {letters2}"


def compute_fraud_risk(claim, claimant, policy, vehicle, claimant_claims_count):
    """Compute fraud risk score based on multiple weighted factors."""
    factors = {}

    # Factor 1: Claim frequency
    freq_score = min(claimant_claims_count / 5.0, 1.0)
    factors["claim_frequency"] = freq_score

    # Factor 2: Reporting delay
    delay_days = (claim["date_reported"] - claim["date_of_incident"]).days
    delay_score = min(delay_days / 30.0, 1.0)
    factors["reporting_delay"] = delay_score

    # Factor 3: Cost to vehicle value ratio
    ratio = claim["estimated_repair_cost_gbp"] / max(vehicle["estimated_value_gbp"], 1)
    cost_score = min(ratio, 1.0)
    factors["cost_value_ratio"] = cost_score

    # Factor 4: Policy age at claim
    policy_age_days = (claim["date_of_incident"] - policy["start_date"]).days
    age_score = max(1.0 - policy_age_days / 365.0, 0.0)
    factors["policy_age"] = age_score

    # Factor 5: Injury claimed
    injury_score = 0.3 if claim["injury_claimed"] else 0.0
    factors["injury_claimed"] = injury_score

    weights = {
        "claim_frequency": 0.25,
        "reporting_delay": 0.15,
        "cost_value_ratio": 0.25,
        "policy_age": 0.20,
        "injury_claimed": 0.15,
    }
    overall = sum(factors[k] * weights[k] for k in weights)
    return round(overall, 3)


def create_database():
    """Create SQLite database with schema."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()

    c.execute("""
        CREATE TABLE claimants (
            claimant_id TEXT PRIMARY KEY,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            date_of_birth DATE NOT NULL,
            postcode TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            licence_years INTEGER NOT NULL,
            previous_claims_count INTEGER DEFAULT 0
        )
    """)

    c.execute("""
        CREATE TABLE vehicles (
            vehicle_id TEXT PRIMARY KEY,
            registration TEXT NOT NULL,
            make TEXT NOT NULL,
            model TEXT NOT NULL,
            year INTEGER NOT NULL,
            vehicle_type TEXT NOT NULL,
            engine_size_cc INTEGER NOT NULL,
            estimated_value_gbp REAL NOT NULL,
            colour TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE policies (
            policy_id TEXT PRIMARY KEY,
            claimant_id TEXT NOT NULL,
            vehicle_id TEXT NOT NULL,
            policy_type TEXT NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            annual_premium_gbp REAL NOT NULL,
            excess_gbp REAL NOT NULL,
            ncd_years INTEGER DEFAULT 0,
            FOREIGN KEY (claimant_id) REFERENCES claimants(claimant_id),
            FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id)
        )
    """)

    c.execute("""
        CREATE TABLE claims (
            claim_id TEXT PRIMARY KEY,
            policy_id TEXT NOT NULL,
            date_of_incident DATE NOT NULL,
            date_reported DATE NOT NULL,
            incident_type TEXT NOT NULL,
            incident_description TEXT NOT NULL,
            fault_status TEXT NOT NULL,
            location TEXT NOT NULL,
            police_report_filed INTEGER DEFAULT 0,
            injury_claimed INTEGER DEFAULT 0,
            estimated_repair_cost_gbp REAL NOT NULL,
            approved_payout_gbp REAL,
            claim_status TEXT NOT NULL,
            assigned_handler TEXT NOT NULL,
            fraud_risk_score REAL DEFAULT 0.0,
            created_at DATETIME NOT NULL,
            updated_at DATETIME NOT NULL,
            FOREIGN KEY (policy_id) REFERENCES policies(policy_id)
        )
    """)

    conn.commit()
    return conn


def generate_claimants(conn, n=300):
    """Generate claimant records."""
    claimants = []
    for i in range(1, n + 1):
        claimant = {
            "claimant_id": f"CLT-{i:04d}",
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "date_of_birth": fake.date_of_birth(minimum_age=18, maximum_age=75).isoformat(),
            "postcode": fake.postcode(),
            "email": fake.email(),
            "phone": fake.phone_number(),
            "licence_years": random.randint(1, 40),
            "previous_claims_count": 0,
        }
        claimants.append(claimant)

    conn.executemany(
        """INSERT INTO claimants VALUES
        (:claimant_id, :first_name, :last_name, :date_of_birth,
         :postcode, :email, :phone, :licence_years, :previous_claims_count)""",
        claimants,
    )
    conn.commit()
    return claimants


def generate_vehicles(conn, n=350):
    """Generate vehicle records."""
    vehicles = []
    for i in range(1, n + 1):
        make, models = random.choice(VEHICLE_DATA)
        model = random.choice(models)
        year = random.randint(2008, 2025)
        age = 2025 - year

        # Value based on make prestige and age
        base_value = {
            "BMW": 25000, "Audi": 24000, "Mercedes-Benz": 28000, "MINI": 18000,
        }.get(make, 15000)
        depreciation = max(0.3, 1.0 - age * 0.08)
        value = round(base_value * depreciation * random.uniform(0.8, 1.2), 2)

        vehicle = {
            "vehicle_id": f"VEH-{i:04d}",
            "registration": generate_uk_reg(),
            "make": make,
            "model": model,
            "year": year,
            "vehicle_type": random.choice(VEHICLE_TYPES),
            "engine_size_cc": random.choice([1000, 1200, 1400, 1600, 1800, 2000, 2500, 3000]),
            "estimated_value_gbp": value,
            "colour": random.choice(COLOURS),
        }
        vehicles.append(vehicle)

    conn.executemany(
        """INSERT INTO vehicles VALUES
        (:vehicle_id, :registration, :make, :model, :year,
         :vehicle_type, :engine_size_cc, :estimated_value_gbp, :colour)""",
        vehicles,
    )
    conn.commit()
    return vehicles


def generate_policies(conn, claimants, vehicles, n=400):
    """Generate policy records."""
    policies = []
    for i in range(1, n + 1):
        claimant = random.choice(claimants)
        vehicle = random.choice(vehicles)
        start = fake.date_between(start_date="-3y", end_date="-30d")
        end = start + timedelta(days=365)

        # Premium based on vehicle value, claimant age, licence years
        dob = datetime.fromisoformat(claimant["date_of_birth"])
        age = (datetime.now() - dob).days // 365
        age_factor = 1.5 if age < 25 else (1.0 if age < 65 else 1.2)
        value_factor = vehicle["estimated_value_gbp"] / 15000
        premium = round(400 * age_factor * value_factor * random.uniform(0.7, 1.4), 2)

        policy = {
            "policy_id": f"POL-{i:04d}",
            "claimant_id": claimant["claimant_id"],
            "vehicle_id": vehicle["vehicle_id"],
            "policy_type": random.choices(
                POLICY_TYPES, weights=[0.6, 0.3, 0.1]
            )[0],
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "annual_premium_gbp": premium,
            "excess_gbp": random.choice([100, 150, 200, 250, 300, 500]),
            "ncd_years": random.randint(0, 9),
        }
        policies.append(policy)

    conn.executemany(
        """INSERT INTO policies VALUES
        (:policy_id, :claimant_id, :vehicle_id, :policy_type,
         :start_date, :end_date, :annual_premium_gbp, :excess_gbp, :ncd_years)""",
        policies,
    )
    conn.commit()
    return policies


def generate_claims(conn, policies, claimants, vehicles, n=500):
    """Generate claim records with fraud risk scores."""
    # Build lookup maps
    policy_map = {p["policy_id"]: p for p in policies}
    claimant_map = {c["claimant_id"]: c for c in claimants}
    vehicle_map = {v["vehicle_id"]: v for v in vehicles}

    # Track claims per claimant for fraud scoring
    claimant_claims_count = {}

    claims = []
    for i in range(1, n + 1):
        policy = random.choice(policies)
        claimant = claimant_map[policy["claimant_id"]]
        vehicle = vehicle_map[policy["vehicle_id"]]

        policy_start = datetime.fromisoformat(policy["start_date"])
        policy_end = datetime.fromisoformat(policy["end_date"])

        # Incident date within policy period
        max_days = (policy_end - policy_start).days
        if max_days <= 0:
            max_days = 365
        incident_date = policy_start + timedelta(days=random.randint(1, max_days))

        # Reporting delay (most within 3 days, some suspicious delays)
        if random.random() < 0.08:  # 8% suspicious delay
            delay = random.randint(10, 45)
        else:
            delay = random.randint(0, 5)
        report_date = incident_date + timedelta(days=delay)

        incident_type = random.choices(
            INCIDENT_TYPES,
            weights=[0.25, 0.20, 0.15, 0.08, 0.07, 0.05, 0.10, 0.10],
        )[0]

        # Repair cost based on incident type and vehicle value
        cost_multiplier = {
            "Collision": 0.3, "Rear-End": 0.2, "Side Impact": 0.25,
            "Parking Damage": 0.08, "Theft": 0.9, "Vandalism": 0.15,
            "Weather Damage": 0.12, "Hit and Run": 0.25,
        }.get(incident_type, 0.2)

        base_cost = vehicle["estimated_value_gbp"] * cost_multiplier
        repair_cost = round(base_cost * random.uniform(0.5, 2.0), 2)
        repair_cost = max(200, min(repair_cost, vehicle["estimated_value_gbp"] * 1.2))

        injury = random.random() < 0.15
        police = incident_type in ("Theft", "Hit and Run", "Vandalism") or random.random() < 0.3
        fault = random.choices(FAULT_STATUSES, weights=[0.35, 0.40, 0.10, 0.15])[0]

        status = random.choices(
            CLAIM_STATUSES, weights=[0.15, 0.20, 0.25, 0.10, 0.25, 0.05]
        )[0]

        approved_payout = None
        if status in ("Approved", "Settled"):
            approved_payout = round(repair_cost * random.uniform(0.7, 1.0), 2)

        now = datetime.now()
        created = report_date
        updated = created + timedelta(days=random.randint(1, 60))

        cid = claimant["claimant_id"]
        claimant_claims_count[cid] = claimant_claims_count.get(cid, 0) + 1

        claim_data = {
            "date_of_incident": incident_date,
            "date_reported": report_date,
            "estimated_repair_cost_gbp": repair_cost,
            "injury_claimed": injury,
        }
        policy_data = {
            "start_date": policy_start,
        }
        vehicle_data = {
            "estimated_value_gbp": vehicle["estimated_value_gbp"],
        }

        fraud_score = compute_fraud_risk(
            claim_data, claimant, policy_data, vehicle_data,
            claimant_claims_count[cid],
        )

        # Force some high-risk claims for demo purposes
        if status == "Fraud Investigation":
            fraud_score = round(random.uniform(0.7, 0.95), 3)

        claim = {
            "claim_id": f"CLM-{i:04d}",
            "policy_id": policy["policy_id"],
            "date_of_incident": incident_date.date().isoformat(),
            "date_reported": report_date.date().isoformat(),
            "incident_type": incident_type,
            "incident_description": generate_incident_description(),
            "fault_status": fault,
            "location": random.choice(UK_CITIES),
            "police_report_filed": 1 if police else 0,
            "injury_claimed": 1 if injury else 0,
            "estimated_repair_cost_gbp": repair_cost,
            "approved_payout_gbp": approved_payout,
            "claim_status": status,
            "assigned_handler": random.choice(HANDLERS),
            "fraud_risk_score": fraud_score,
            "created_at": created.isoformat(),
            "updated_at": updated.isoformat(),
        }
        claims.append(claim)

    conn.executemany(
        """INSERT INTO claims VALUES
        (:claim_id, :policy_id, :date_of_incident, :date_reported,
         :incident_type, :incident_description, :fault_status, :location,
         :police_report_filed, :injury_claimed, :estimated_repair_cost_gbp,
         :approved_payout_gbp, :claim_status, :assigned_handler,
         :fraud_risk_score, :created_at, :updated_at)""",
        claims,
    )

    # Update claimant previous_claims_count
    for cid, count in claimant_claims_count.items():
        conn.execute(
            "UPDATE claimants SET previous_claims_count = ? WHERE claimant_id = ?",
            (count, cid),
        )

    conn.commit()
    return claims


def generate_documents(conn):
    """Generate text document files for each claim."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    # Clear existing documents
    for f in DOCS_DIR.glob("*.txt"):
        f.unlink()

    cursor = conn.execute("""
        SELECT c.claim_id, c.incident_type, c.incident_description,
               c.date_of_incident, c.date_reported, c.location,
               c.estimated_repair_cost_gbp, c.fault_status,
               c.police_report_filed, c.injury_claimed,
               cl.first_name, cl.last_name, cl.postcode, cl.phone, cl.email,
               cl.licence_years,
               v.registration, v.make, v.model, v.year, v.colour,
               v.estimated_value_gbp,
               p.policy_id, p.policy_type, p.excess_gbp, p.ncd_years
        FROM claims c
        JOIN policies p ON c.policy_id = p.policy_id
        JOIN claimants cl ON p.claimant_id = cl.claimant_id
        JOIN vehicles v ON p.vehicle_id = v.vehicle_id
    """)

    count = 0
    for row in cursor.fetchall():
        (claim_id, incident_type, description, date_incident, date_reported,
         location, repair_cost, fault, police, injury,
         first_name, last_name, postcode, phone, email, licence_years,
         reg, make, model, year, colour, vehicle_value,
         policy_id, policy_type, excess, ncd) = row

        # 1. Claim Form (always generated)
        claim_form = f"""MOTOR INSURANCE CLAIM FORM
{'='*50}
Reference: {claim_id}
Policy Number: {policy_id}
Date Submitted: {date_reported}

CLAIMANT DETAILS
{'-'*30}
Name: {first_name} {last_name}
Postcode: {postcode}
Phone: {phone}
Email: {email}
Years Holding Licence: {licence_years}

VEHICLE DETAILS
{'-'*30}
Registration: {reg}
Vehicle: {colour} {year} {make} {model}
Estimated Value: {vehicle_value:,.2f} GBP

POLICY DETAILS
{'-'*30}
Policy Type: {policy_type}
Excess: {excess:,.2f} GBP
No-Claims Discount: {ncd} years

INCIDENT DETAILS
{'-'*30}
Date of Incident: {date_incident}
Location: {location}
Type: {incident_type}
Fault Status: {fault}
Police Report Filed: {'Yes' if police else 'No'}
Injury Claimed: {'Yes' if injury else 'No'}

Description:
{description}

DECLARATION
{'-'*30}
I declare that the information provided is true and complete
to the best of my knowledge.

Signed: {first_name} {last_name}
Date: {date_reported}
"""
        (DOCS_DIR / f"{claim_id}_claim_form.txt").write_text(claim_form)
        count += 1

        # 2. Damage Report (80% of claims)
        if random.random() < 0.80:
            damage_items = random.sample(DAMAGE_DESCRIPTIONS, k=random.randint(1, 3))
            labour_hours = random.randint(2, 20)
            parts_cost = round(repair_cost * random.uniform(0.4, 0.6), 2)
            labour_cost = round(repair_cost - parts_cost, 2)

            damage_report = f"""VEHICLE DAMAGE ASSESSMENT REPORT
{'='*50}
Claim Reference: {claim_id}
Assessment Date: {date_reported}
Assessor: {fake.name()}

VEHICLE INSPECTED
{'-'*30}
Registration: {reg}
Vehicle: {year} {make} {model}
Colour: {colour}
Odometer Reading: {random.randint(5000, 150000):,} miles
Pre-Incident Condition: {'Good' if random.random() > 0.3 else 'Fair'}

DAMAGE IDENTIFIED
{'-'*30}
"""
            for j, item in enumerate(damage_items, 1):
                severity = random.choice(["Minor", "Moderate", "Severe"])
                damage_report += f"{j}. {item} - Severity: {severity}\n"

            damage_report += f"""
REPAIR ASSESSMENT
{'-'*30}
Repair Viable: {'Yes' if repair_cost < vehicle_value * 0.7 else 'No - potential write-off'}
Estimated Labour: {labour_hours} hours at 55.00 GBP/hr = {labour_cost:,.2f} GBP
Estimated Parts: {parts_cost:,.2f} GBP
Total Estimate: {repair_cost:,.2f} GBP
Vehicle Value: {vehicle_value:,.2f} GBP
Repair-to-Value Ratio: {repair_cost/vehicle_value:.0%}

RECOMMENDATION
{'-'*30}
"""
            if repair_cost > vehicle_value * 0.7:
                damage_report += "WRITE-OFF: Repair cost exceeds economic threshold.\n"
                damage_report += f"Recommended settlement: {vehicle_value * 0.85:,.2f} GBP (market value less salvage).\n"
            else:
                damage_report += "APPROVE REPAIR: Damage is repairable within economic limits.\n"
                damage_report += f"Authorised repair amount: {repair_cost:,.2f} GBP.\n"

            (DOCS_DIR / f"{claim_id}_damage_report.txt").write_text(damage_report)
            count += 1

        # 3. Cost Estimate (60% of claims)
        if random.random() < 0.60:
            n_items = random.randint(3, 8)
            items = []
            remaining = repair_cost
            for j in range(n_items):
                if j == n_items - 1:
                    item_cost = remaining
                else:
                    item_cost = round(remaining * random.uniform(0.1, 0.4), 2)
                    remaining -= item_cost

                part_names = [
                    "Front bumper assembly", "Rear bumper cover", "Headlight unit",
                    "Wing panel respray", "Door skin replacement", "Windscreen replacement",
                    "Bonnet realignment", "Paint blend and finish", "Labour - panel removal",
                    "Labour - structural repair", "Alloy wheel refurbishment",
                    "Interior trim repair", "Electrical diagnostics", "MOT and road test",
                    "Courtesy car provision", "Recovery and storage",
                ]
                items.append((random.choice(part_names), round(item_cost, 2)))

            cost_estimate = f"""REPAIR COST ESTIMATE
{'='*50}
Claim Reference: {claim_id}
Garage: {fake.company()} Motor Services
Date: {date_reported}

VEHICLE
{'-'*30}
{year} {make} {model} ({reg})

ITEMISED COSTS
{'-'*50}
{"Item":<35} {"Cost (GBP)":>12}
{'-'*50}
"""
            total = 0
            for item_name, item_cost in items:
                cost_estimate += f"{item_name:<35} {item_cost:>12,.2f}\n"
                total += item_cost

            vat = round(total * 0.20, 2)
            cost_estimate += f"""{'-'*50}
{"Subtotal":<35} {total:>12,.2f}
{"VAT (20%)":<35} {vat:>12,.2f}
{'-'*50}
{"TOTAL":<35} {total + vat:>12,.2f}

PAYMENT TERMS
{'-'*30}
Payment due within 30 days of authorisation.
Guarantee: 3 years on all bodywork repairs.
"""
            (DOCS_DIR / f"{claim_id}_cost_estimate.txt").write_text(cost_estimate)
            count += 1

    return count


def main():
    print("=" * 60)
    print("  MCP Insurance Claims - Data Generator")
    print("=" * 60)

    print("\n1. Creating database schema...")
    conn = create_database()
    print(f"   Database: {DB_PATH}")

    print("\n2. Generating claimants (300)...")
    claimants = generate_claimants(conn, n=300)
    print(f"   Created {len(claimants)} claimants")

    print("\n3. Generating vehicles (350)...")
    vehicles = generate_vehicles(conn, n=350)
    print(f"   Created {len(vehicles)} vehicles")

    print("\n4. Generating policies (400)...")
    policies = generate_policies(conn, claimants, vehicles, n=400)
    print(f"   Created {len(policies)} policies")

    print("\n5. Generating claims (500)...")
    claims = generate_claims(conn, policies, claimants, vehicles, n=500)
    print(f"   Created {len(claims)} claims")

    print("\n6. Generating claim documents...")
    doc_count = generate_documents(conn)
    print(f"   Created {doc_count} document files in {DOCS_DIR}")

    # Summary stats
    cursor = conn.cursor()
    high_risk = cursor.execute(
        "SELECT COUNT(*) FROM claims WHERE fraud_risk_score > 0.7"
    ).fetchone()[0]
    avg_cost = cursor.execute(
        "SELECT AVG(estimated_repair_cost_gbp) FROM claims"
    ).fetchone()[0]
    total_payout = cursor.execute(
        "SELECT SUM(approved_payout_gbp) FROM claims WHERE approved_payout_gbp IS NOT NULL"
    ).fetchone()[0]

    print(f"\n{'='*60}")
    print("  Summary")
    print(f"{'='*60}")
    print(f"  Total claims:       500")
    print(f"  High-risk claims:   {high_risk} (fraud_risk_score > 0.7)")
    print(f"  Average repair cost: {avg_cost:,.2f} GBP")
    print(f"  Total payouts:       {total_payout:,.2f} GBP")
    print(f"  Documents created:   {doc_count}")
    print(f"\n  Database saved to: {DB_PATH}")
    print(f"  Documents saved to: {DOCS_DIR}")

    conn.close()
    print("\nDone! Run 'python check_setup.py' to verify.\n")


if __name__ == "__main__":
    main()
