import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
from sqlalchemy import *
from datetime import datetime
from urllib.parse import quote
import traceback

current_date = datetime.now()
current_month = current_date.strftime('%b')
current_year = current_date.year


def rename_columns(input_df):
    original_columns = list(input_df.columns)

    def to_camel_case(text):
        text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
        words = text.split()
        return ''.join(word.capitalize() for word in words)

    new_columns = [to_camel_case(col) for col in original_columns]
    return dict(zip(original_columns, new_columns))


#engine = create_engine("mysql://rahul:%s@192.168.0.7:3306/assam_rera" % quote("Rahul@$0204"))
engine = create_engine("mysql://Shraddha:%s@localhost:3306/assam_rera" % quote("Smart@2025"))

url = "https://rera.assam.gov.in/admincontrol/registered_projects/1"

payload = {}
headers = {
    'Accept': 'text/soup,application/xsoup+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'en-US,en;q=0.9',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
    'Pragma': 'no-cache',
    'Referer': 'https://www.google.com/',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'cross-site',
    'Sec-Fetch-User': '?1',
    'Upgrade-Insecure-Requests': '1',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (Ksoup, like Gecko) Chrome/139.0.0.0 Safari/537.36',
    'sec-ch-ua': '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
}

response = requests.request("GET", url, headers=headers, data=payload)
main_soup = BeautifulSoup(response.text, 'html.parser')

rows = main_soup.find_all('tr')

all_data = []

try:
    for row in rows:
        cells = row.find_all('td')
        if len(cells) < 14:
            continue

        serial_no = cells[0].get_text(strip=True)
        reg_cert_num = cells[1].get_text(strip=True)
        project_name = cells[2].get_text(strip=True)
        promoter = cells[3].get_text(strip=True)
        project_location = cells[4].get_text(" ", strip=True)
        project_district = cells[5].get_text(strip=True)

        details_cell = cells[6]
        details_text = details_cell.get_text(strip=True)
        details_link = details_cell.find('a')
        details_url = details_link['href'] if details_link and details_link.has_attr('href') else ''

        approve_date = cells[11].get_text(strip=True)
        expiry_date = cells[12].get_text(strip=True)

        all_data.append([
            serial_no,
            reg_cert_num,
            project_name,
            promoter,
            project_location,
            project_district,
            details_text,
            details_url,
            approve_date,
            expiry_date
        ])

    columns = [
        "SerialNo.",
        "Certificate_number",
        "ProjectName",
        "promoter",
        "ProjectLocation",
        "ProjectDistrict",
        "DetailsText",
        "DetailsUrl",
        "ApproveDate",
        "ExpiryDate"
    ]

    main_df = pd.DataFrame(all_data, columns=columns)
    main_df['Month'] = current_month
    main_df['Year'] = current_year

    dict_of_renamed_columns = rename_columns(main_df)
    main_df.rename(columns=dict_of_renamed_columns, inplace=True)

    main_df.to_sql('tbl_assam_rera_main_details', con=engine, index=False, if_exists='append')

except Exception as e:
    print(f"Unexpected error for Basic project: str{e}")

headerss = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'en-US,en;q=0.9',
    'Cache-Control': 'max-age=0',
    'Connection': 'keep-alive',
    'Referer': 'https://rera.assam.gov.in/admincontrol/registered_projects/1',
    'Sec-Fetch-Dest': 'document',
    'Sec-Fetch-Mode': 'navigate',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-Fetch-User': '?1',
    'Upgrade-Insecure-Requests': '1',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36',
    'sec-ch-ua': '"Not;A=Brand";v="99", "Google Chrome";v="139", "Chromium";v="139"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
}

for index, row in main_df.iterrows():
    url = row['Detailsurl']
    project_id = row['Certificatenumber']

    if not url.startswith('http'):
        url = 'https://rera.assam.gov.in' + url

    # print(f"\n Processing [{index + 1}/{len(main_df)}]: {Certificatenumber}")
    print(f"\n Processing [{index + 1}/{len(main_df)}]: {project_id}")
    response = requests.get(url, headers=headerss, timeout=10)
    if response.status_code != 200:
        print(f"Failed to fetch {url} (status code {response.status_code})")
        continue
    soup = BeautifulSoup(response.text, 'html.parser')
    # ===================================================== Promoters =====================================================#
    try:
        labels_map = {
            "Name": "1. Name",
            "Father's Name": "2. Father's Name",
            "Phone(Landline)": "Phone(Landline)",
            "Phone(Mobile)": "Phone(Mobile)",
            "Email ID": "Email ID",
            "Registration number/Details of the firm": "Registration number",
            "PAN of the firm": "PAN",
            "Website": "Website",
            "P.O.": "P.O.",
            "P.S.": "P.S.",
            "PIN": "PIN",
            "District": "District",
            "Ward No.": "Ward No.",
            "Landmark": "Landmark",
            "Road Name": "Road Name",
            "Town/ Village": "Town/ Village",
        }

        data = {}

        for key, label_text in labels_map.items():
            label_tag = None
            pattern = re.compile(re.escape(label_text).replace(r'\ ', r'\s*'), re.I)

            for lbl in soup.find_all("label"):
                lbl_text = lbl.get_text(separator=' ', strip=True)
                if pattern.search(lbl_text):
                    label_tag = lbl
                    break

            val = None

            if label_tag:
                td = label_tag.find_parent("td")
                if td:
                    if key in ["Phone(Landline)", "Phone(Mobile)"]:
                        next_td = td.find_next_sibling("td")
                        if next_td:
                            b_tag = next_td.find("b")
                            if b_tag and b_tag.get_text(strip=True):
                                val = b_tag.get_text(strip=True)

                if val is None:
                    tr = label_tag.find_parent("tr")
                    if tr:
                        tds = tr.find_all("td")
                        if len(tds) >= 3:
                            b_tag = tds[2].find("b")
                            if b_tag and b_tag.get_text(strip=True):
                                val = b_tag.get_text(strip=True)
                            else:
                                txt = tds[2].get_text(separator=' ', strip=True)
                                txt = txt.replace(label_text, "").strip()
                                if txt:
                                    val = txt

                if val is None:
                    b_tag = label_tag.find("b")
                    if b_tag and b_tag.get_text(strip=True):
                        val = b_tag.get_text(strip=True)

                if val is None:
                    parent_td = label_tag.find_parent("td")
                    if parent_td:
                        texts_after = []
                        found = False
                        for child in parent_td.children:
                            if child == label_tag:
                                found = True
                                continue
                            if found:
                                if getattr(child, 'name', None) == 'b':
                                    b_text = child.get_text(strip=True)
                                    if b_text:
                                        val = b_text
                                        break

                                if isinstance(child, str):
                                    t = child.strip()
                                    if t:
                                        val = t
                                        break

                if val:
                    val = val.strip()
                else:
                    val = None

            data[key] = val

        for b in soup.find_all("b"):
            text = b.get_text(strip=True)
            next_sibling = b.next_sibling
            if text and next_sibling and "Number Shared by Promoter" in str(next_sibling):
                if re.fullmatch(r"\d{10}", text):
                    if not data.get("Phone(Mobile)"):
                        data["Phone(Mobile)"] = text
                    elif not data.get("Phone(Landline)"):
                        data["Phone(Landline)"] = text

        promoter_df = pd.DataFrame([data])

        promoter_df["ReraNo"] = project_id
        promoter_df['Month'] = current_month
        promoter_df['Year'] = current_year

        dict_of_renamed_columns = rename_columns(promoter_df)
        promoter_df.rename(columns=dict_of_renamed_columns, inplace=True)

        promoter_df.to_sql('tbl_assam_rera_promoter_details', con=engine, index=False, if_exists='append')

    except Exception as e:
        print(f"Unexpected error for promter project {project_id}: {e}")

    # ===================================================== Person =====================================================#
    try:
        def extract_persons_from_soup(soup):
            persons = []
            rows = soup.find_all('tr')

            person_data = {}
            collecting = False

            person_start_keywords = ['partner', 'person/partner', 'authorized', 'director', 'managing director', 'hod',
                                     'ceo']

            for i, row in enumerate(rows):
                labels = row.find_all('label')
                if not labels:
                    continue

                role_found = False
                for label in labels:
                    label_text = label.get_text(strip=True).lower()
                    if any(keyword in label_text for keyword in person_start_keywords):
                        if person_data:
                            persons.append(person_data)
                            person_data = {}
                        person_data['Role'] = label.get_text(strip=True)
                        collecting = True
                        role_found = True
                        break

                if role_found:
                    continue

                if collecting:
                    for label in labels:
                        label_text = label.get_text(strip=True)
                        b_tag = label.find('b')
                        if not b_tag:
                            b_tag = label.find_next_sibling('b')
                        if b_tag:
                            value = b_tag.get_text(strip=True)
                            field_name = normalize_field_name(label_text)
                            if field_name and value:
                                if field_name not in person_data or field_name == 'Role':
                                    person_data[field_name] = value
                        else:
                            if ':' in label_text:
                                parts = label_text.split(':', 1)
                                field_name = normalize_field_name(parts[0])
                                value = parts[1].strip()
                                if field_name and value:
                                    if field_name not in person_data or field_name == 'Role':
                                        person_data[field_name] = value

            if person_data:
                persons.append(person_data)

            return persons


        def normalize_field_name(label_text):
            label_text = label_text.lower().strip()
            if 'name' in label_text:
                return 'Name'
            elif 'role' in label_text:
                return 'Role'
            elif 'office address' in label_text:
                return 'Office Address'
            elif 'phone(mobile)' in label_text or 'phone (mobile)' in label_text:
                return 'Phone (Mobile)'
            elif 'phone(landline)' in label_text or 'phone (landline)' in label_text:
                return 'Phone (Landline)'
            elif 'email id' in label_text:
                return 'Email ID'
            elif 'district' in label_text:
                return 'District'
            elif 'road name' in label_text:
                return 'Road Name'
            elif 'town' in label_text or 'village' in label_text:
                return 'Town/Village'
            elif 'pin' in label_text:
                return 'PIN'
            elif 'pan no' in label_text:
                return 'PAN No.'
            elif 'whatsapp no' in label_text:
                return 'WhatsApp No.'
            elif 'ward no' in label_text:
                return 'Ward No.'
            elif 'landmark' in label_text:
                return 'Landmark'
            elif 'bylane' in label_text:
                return 'Bylane'
            elif 'p.o.' in label_text or 'po' in label_text:
                return 'P.O.'
            elif 'p.s.' in label_text or 'ps' in label_text:
                return 'P.S.'
            else:
                return None


        def extract_and_classify(soup):
            persons = extract_persons_from_soup(soup)
            df = pd.DataFrame(persons)
            return df


        member_df = extract_and_classify(soup)

        member_df["ReraNo"] = project_id
        member_df['Month'] = current_month
        member_df['Year'] = current_year

        dict_of_renamed_columns = rename_columns(member_df)
        member_df.rename(columns=dict_of_renamed_columns, inplace=True)

        member_df.to_sql('tbl_assam_rera_member_details', con=engine, index=False, if_exists='append')

    except Exception as e:
        print(f"Unexpected error for person project {project_id}: {e}")

    # ===================================================== Land-Project Details =====================================================#
    try:
        data = {
            # Project Details
            "Project Name": None,
            "Site Address": None,
            "Mouza/Circle": None,
            "District": None,
            "WhatsApp No": None,
            "Ward No": None,
            "Road Name": None,
            "Landmark": None,
            "Town/Village": None,
            "Bylane": None,
            "P.O.": None,
            "P.S.": None,
            "PIN": None,

            # Site Office Contact
            "Site Landline": None,
            "Site Mobile": None,
            "Site Email": None,

            # Contact Person Info
            "Contact Person": None,
            "Designation": None,
            "Contact Landline": None,
            "Contact Mobile": None,
            "Contact Email": None,
            "Contact WhatsApp": None,
            "Contact P.O.": None,
            "Contact P.S.": None,
            "Contact PIN": None,
            "Contact House No.": None,
            "Contact Bylane": None,
            "Contact Ward No": None,
            "Contact Road Name": None,
            "Contact Landmark": None,
            "Contact Town/Village": None,
        }

        current_section = None

        for tr in soup.find_all("tr"):
            tds = tr.find_all("td")
            if not tds or len(tds) < 2:
                continue

            first_td_text = tds[0].get_text(strip=True)
            second_td_label_tag = tds[1].find("label")
            second_td_text = tds[1].get_text(strip=True)

            if "3. Contact details of the site office" in tr.get_text():
                current_section = "site_office"
                continue
            elif "4. Contact person at the site office" in tr.get_text():
                current_section = "contact_person"
                continue

            if first_td_text:
                label_tag = tds[0].find("label")
                label = label_tag.get_text(strip=True) if label_tag else first_td_text
                value_td = tds[-1]
            else:
                label = second_td_label_tag.get_text(strip=True) if second_td_label_tag else second_td_text
                value_td = tds[-1]

            value_b_tag = value_td.find("b")
            value = value_b_tag.get_text(strip=True) if value_b_tag else value_td.get_text(strip=True)

            value = value.split('(')[0].strip()

            if label == "1. Name of the project":
                data["Project Name"] = value
            elif label.startswith("2. Address of the site of the project"):
                data["Site Address"] = value
            elif label == "Mouza/ Circle":
                data["Mouza/Circle"] = value
            elif label == "District":
                data["District"] = value
            elif label == "WhatsApp No.":
                if current_section == "site_office":
                    data["WhatsApp No"] = value
                elif current_section == "contact_person":
                    data["Contact WhatsApp"] = value
            elif label == "Ward No.":
                if current_section == "site_office":
                    data["Ward No"] = value
                elif current_section == "contact_person":
                    data["Contact Ward No"] = value
            elif label == "Road Name":
                if current_section == "site_office":
                    data["Road Name"] = value
                elif current_section == "contact_person":
                    data["Contact Road Name"] = value
            elif label == "Landmark":
                if current_section == "site_office":
                    data["Landmark"] = value
                elif current_section == "contact_person":
                    data["Contact Landmark"] = value
            elif label == "Town/ Village":
                if current_section == "site_office":
                    data["Town/Village"] = value
                elif current_section == "contact_person":
                    data["Contact Town/Village"] = value
            elif label == "Bylane":
                if current_section == "site_office":
                    data["Bylane"] = value
                elif current_section == "contact_person":
                    data["Contact Bylane"] = value
            elif label == "P.O.":
                if current_section == "site_office":
                    data["P.O."] = value
                elif current_section == "contact_person":
                    data["Contact P.O."] = value
            elif label == "P.S.":
                if current_section == "site_office":
                    data["P.S."] = value
                elif current_section == "contact_person":
                    data["Contact P.S."] = value
            elif label == "PIN":
                if current_section == "site_office":
                    data["PIN"] = value
                elif current_section == "contact_person":
                    data["Contact PIN"] = value
            elif label == "Phone(Landline)":
                if current_section == "site_office":
                    data["Site Landline"] = value if value else None
                elif current_section == "contact_person":
                    data["Contact Landline"] = value if value else None
            elif label == "Phone(Mobile)":
                mobile = value.split()[0] if value else None
                if current_section == "site_office":
                    data["Site Mobile"] = mobile
                elif current_section == "contact_person":
                    data["Contact Mobile"] = mobile
            elif label == "Email":
                if current_section == "site_office":
                    data["Site Email"] = value
                elif current_section == "contact_person":
                    data["Contact Email"] = value
            elif label == "Name" and current_section == "contact_person":
                data["Contact Person"] = value
            elif label == "Designation" and current_section == "contact_person":
                data["Designation"] = value
            elif label == "House No." and current_section == "contact_person":
                data["Contact House No."] = value

        project_df = pd.DataFrame([data])
        project_df["ReraNo"] = project_id
        project_df['Month'] = current_month
        project_df['Year'] = current_year

        dict_of_renamed_columns = rename_columns(project_df)
        project_df.rename(columns=dict_of_renamed_columns, inplace=True)

        project_df.to_sql('tbl_assam_rera_project_details', con=engine, index=False, if_exists='append')

    except Exception as e:
        print(f"Unexpected error for project {project_id}: {e}")

    # ===================================================== Land Details =====================================================#
    try:
        land_usage_data = []
        total_area = None

        for table in soup.find_all('table'):
            rows = table.find_all('tr')

            if not rows or "land area under usage" not in rows[0].get_text(strip=True).lower():
                continue

            for row in rows[1:]:
                cols = row.find_all('td')
                if not cols:
                    continue

                if 'total' in cols[0].get_text(strip=True).lower():
                    total_area = cols[-1].get_text(strip=True)
                    continue

                if len(cols) >= 3:
                    land_usage_data.append({
                        "Sr. No.": cols[0].get_text(strip=True),
                        "Land Usage": cols[1].get_text(strip=True),
                        "Area (Acres)": float(cols[2].get_text(strip=True))
                    })

            break
        if total_area is not None:
            land_usage_data.append({
                "Sr. No.": "13",
                "Land Usage": "Total",
                "Area (Acres)": float(total_area)
            })

        land_usage_df = pd.DataFrame(land_usage_data)
        land_usage_df["ReraNo"] = project_id
        land_usage_df['Month'] = current_month
        land_usage_df['Year'] = current_year

        dict_of_renamed_columns = rename_columns(land_usage_df)
        land_usage_df.rename(columns=dict_of_renamed_columns, inplace=True)

        land_usage_df.to_sql('tbl_assam_rera_land_details', con=engine, index=False, if_exists='append')

    except Exception as e:
        print(f"Unexpected error for land {project_id}: {e}")

    # ===================================================== Unit Details =====================================================#
    try:
        tables = soup.find_all("table", class_="table_mst")
        target_table = None

        for table in tables:
            rows = table.find_all("tr")
            if not rows:
                continue
            headers = [td.get_text(strip=True) for td in rows[0].find_all("td")]
            if headers == ["Type", "Type of BHK", "BHK Wise Carpet area(In Square Meter)", "Number of apartments",
                           "Number of towers"]:
                target_table = table
                break

        if target_table:
            table_data = []
            rows = target_table.find_all("tr")[1:]
            for row in rows:
                cells = row.find_all("td")
                if len(cells) == 5:
                    entry = {
                        "Type": cells[0].get_text(strip=True),
                        "BHK Type": cells[1].get_text(strip=True),
                        "Carpet Area (sqm)": cells[2].get_text(strip=True),
                        "Number of Apartments": cells[3].get_text(strip=True),
                        "Number of Towers": cells[4].get_text(strip=True),
                    }
                    table_data.append(entry)

            if table_data:
                unit_df = pd.DataFrame(table_data)
            else:
                print(f"No unit data rows found for project {project_id}")
                unit_df = pd.DataFrame(
                    columns=["Type", "BHK Type", "Carpet Area (sqm)", "Number of Apartments", "Number of Towers"])

        else:
            print(f"Unit table not found for project {project_id}")
            unit_df = pd.DataFrame(
                columns=["Type", "BHK Type", "Carpet Area (sqm)", "Number of Apartments", "Number of Towers"])

        unit_df["ReraNo"] = project_id
        unit_df['Month'] = current_month
        unit_df['Year'] = current_year

        dict_of_renamed_columns = rename_columns(unit_df)
        unit_df.rename(columns=dict_of_renamed_columns, inplace=True)

        unit_df.to_sql('tbl_assam_rera_unit_details', con=engine, index=False, if_exists='append')

    except Exception as e:
        print(f"Unexpected error for Unit project {project_id}: {e}")
        traceback.print_exc()

    # ===================================================== Ammenities Details =====================================================#

    try:
        expected_columns = [
            "Facility",
            "External/ connecting service to be provided by (Name the agency)",
            "Whether Approval taken from the agency concerned. Yes/No (Annex details in folder C)",
            "Date of Application",
            "Date of issue",
            "Date of Expiry"
        ]

        all_approvals = []

        part_c2_divs = soup.find_all("div", id="part_c2")

        for div in part_c2_divs:
            tables = div.find_all("table", class_="table_mst")
            for table in tables:
                header_cells = table.find_all("tr")[0].find_all("td")
                headers = [cell.get_text(strip=True) for cell in header_cells]
                header_set = set(headers)

                if set(expected_columns).issubset(header_set):
                    idx_map = {col: headers.index(col) for col in expected_columns}

                    rows = table.find_all("tr")[1:]
                    for row in rows:
                        cells = row.find_all("td")
                        entry = {}
                        for col in expected_columns:
                            idx = idx_map[col]
                            if idx < len(cells):
                                b_tag = cells[idx].find('b')
                                if b_tag:
                                    text = b_tag.get_text(strip=True)
                                else:
                                    text = cells[idx].get_text(strip=True)
                                entry[col] = text if text else None
                            else:
                                entry[col] = None
                        all_approvals.append(entry)

        if all_approvals:
            ammenities_df = pd.DataFrame(all_approvals)
            ammenities_df["ReraNo"] = project_id
            ammenities_df['Month'] = current_month
            ammenities_df['Year'] = current_year

            if not ammenities_df.empty:
                if isinstance(ammenities_df.columns, pd.Index):
                    ammenities_df.rename(columns={
                        'External/ connecting service to be provided by (Name the agency)': 'ExternalConnectingService',
                        'Whether Approval taken from the agency concerned. Yes/No (Annex details in folder C)': 'ApprovalTakenFromTheAgency'
                    }, inplace=True)
                else:
                    print(f"Skipping rename — columns is not a pd.Index but {type(ammenities_df.columns)}")

                dict_of_renamed_columns = rename_columns(ammenities_df)
                ammenities_df.rename(columns=dict_of_renamed_columns, inplace=True)

                ammenities_df.to_sql('tbl_assam_rera_ammenities_details', con=engine, index=False, if_exists='append')
            else:
                print("Ammenities table not found")

    except Exception as e:
        print(f"Unexpected error for Ammenities project {project_id}: {e}")