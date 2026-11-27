#Importing necessary libraries
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# ABSTRACT CLASS
class StatusRule:
    def determine_status(self):
        raise NotImplementedError

# APPOINTMENT STATUS CLASS
class Appointment(StatusRule):

    def __init__(self, return_visit_date):
        self.return_visit_date = return_visit_date

    def days_missed(self):
        today = pd.Timestamp.today()
        return (today - self.return_visit_date).days

    def determine_status(self):

        missed = self.days_missed()

        if missed <= 0:
            return "Active"

        elif 1 <= missed <= 28:
            return "Missed Appointment"

        elif 29 <= missed <= 90:
            return "IIT"
        else:
            return None #excluding them beacuse they were not active at the start of the quarter


# VIRAL LOAD STATUS CLASS

class ViralLoad(StatusRule):

    def __init__(
        self,
        vl_value,
        vl_date,
        appointment_status
    ):
        self.vl_value = vl_value
        self.vl_date = vl_date
        self.appointment_status = appointment_status

    def determine_status(self):

        # Only active clients get a VL status
        if self.appointment_status != "Active":
            return "Not Active"

        if pd.isna(self.vl_value):
            return "No VL Result"

        if self.vl_value < 1000:
            return "Suppressed"

        return "Unsuppressed"

    def due_for_vl(self):

        # Only active clients can be due for VL
        if self.appointment_status != "Active":
            return False

        if pd.isna(self.vl_date):
            return True

        today = pd.Timestamp.today()
        days_since_vl = (today - self.vl_date).days

        return days_since_vl > 365

# CLIENT CLASS

class Client:

    def __init__(
            self,
            clinic_no,
            age,
            sex,
            art_start_date,
            first_encounter,
            last_encounter,
            return_visit,
            vl_date,
            vl_value
    ):

        self.clinic_no = clinic_no
        self.age = age
        self.sex = sex
        self.art_start_date = art_start_date
        self.first_encounter = first_encounter
        self.last_encounter = last_encounter

        self.appointment = Appointment(return_visit)
        self.viral_load = ViralLoad(vl_value, vl_date)


# DATA LOADER

class ExcelLoader:

    REQUIRED_COLUMNS = [
        "HIV Clinic No",
        "ART Start Date",
        "Age",
        "Sex",
        "First Encounter Date",
        "Last Encounter Date",
        "Return Visit Date",
        "HIV Viral Load Date",
        "HIV Viral Load"
    ]

    def load_data(self, file):

        df = pd.read_excel(file)

        missing = [
            col for col in self.REQUIRED_COLUMNS
            if col not in df.columns
        ]

        if missing:
            raise ValueError(
                f"Missing columns: {', '.join(missing)}"
            )

        date_columns = [
            "ART Start Date",
            "First Encounter Date",
            "Last Encounter Date",
            "Return Visit Date",
            "HIV Viral Load Date"
        ]

        for col in date_columns:
            df[col] = pd.to_datetime(df[col])

        return df


# ANALYTICS

class IndicatorCalculator:

    @staticmethod
    def process(df):

        appointment_status = []
        days_missed = []

        viral_status = []
        vl_due = []

        for _, row in df.iterrows():

            appt = Appointment(
                row["Return Visit Date"]
            )

            # Get appointment status for current client
            appt_status = appt.determine_status()

            vl = ViralLoad(
                row["HIV Viral Load"],
                row["HIV Viral Load Date"],
                appt_status
            )

            appointment_status.append(
                appt_status
            )

            days_missed.append(
                appt.days_missed()
            )

            viral_status.append(
                vl.determine_status()
            )

            vl_due.append(
                vl.due_for_vl()
            )

        df["Appointment Status"] = appointment_status
        df["Days Missed"] = days_missed
        df["VL Status"] = viral_status
        df["VL Due"] = vl_due

        return df


# STREAMLIT APP

st.set_page_config(
    page_title="ART CARE Monitoring Dashboard",
    layout="wide"
)

st.title("ART CARE Monitoring Dashboard  by Lukwago Denis B40077")
st.info("""
### Attention;

Kindly ensure the uploaded Excel file contains the following columns:

1. HIV Clinic No.
2. ART Start Date
3. Age
4. Sex
5. Return Visit Date
6. Last Viral Load Date
7. Viral Load Result
8. Current ART Regimen

Notes:
- Dates should be in Excel date format(dd/mm/yy).
- Viral Load Result should be numeric i.e 1s to 1000000s.
- Column names should match exactly as listed above.
- Don't use wps since dates tend to misalign
- Save the file as .xlsx before uploading.
""")

uploaded_file = st.file_uploader(
    "Upload Excel File",
    type=["xlsx"]
)

if uploaded_file is not None:

    try:

        loader = ExcelLoader()

        df = loader.load_data(
            uploaded_file
        )

        df = IndicatorCalculator.process(df)

        st.success(
            f"{len(df)} clients loaded successfully."
        )

        # ===============================
        # KPI CALCULATIONS
        # ===============================

        active = (
            df["Appointment Status"] == "Active"
        ).sum()

        missed = (
            df["Appointment Status"]
            == "Missed Appointment"
        ).sum()

        iit = (
            df["Appointment Status"]
            == "IIT"
        ).sum()

        due_vl = (
            df["VL Due"] == True
        ).sum()

        unsuppressed = (
            df["VL Status"]
            == "Unsuppressed"
        ).sum()

        # ===============================
        # TABS
        # ===============================

        tab1, tab2, tab3 = st.tabs(
            [
                "📤 Submitted Linelist",
                "📊 Dashboard",
                "📋 Linelists"
            ]
        )

        # ===============================
        # TAB 1: SUBMISSION
        # ===============================

        with tab1:

            st.subheader(
                "Uploaded Dataset Summary"
            )

            st.write(
                f"Successfully uploaded {len(df)} client records."
            )

            st.dataframe(
                df.head(20),
                use_container_width=True
            )

        # ===============================
        # TAB 2: DASHBOARD
        # ===============================

        with tab2:

            c1, c2, c3, c4, c5 = st.columns(5)

            c1.metric("Active", active)
            c2.metric("Missed", missed)
            c3.metric("IIT", iit)
            c4.metric("VL Due", due_vl)
            c5.metric("Unsuppressed", unsuppressed)

            st.divider()

            df["Age Group"] = pd.cut(
                df["Age"],
                bins=[
                    0, 4, 9, 14, 19,
                    24, 29, 39, 49, 120
                ],
                labels=[
                    "0-4",
                    "5-9",
                    "10-14",
                    "15-19",
                    "20-24",
                    "25-29",
                    "30-39",
                    "40-49",
                    "50+"
                ]
            )

            age_status = (
                df.groupby(
                    ["Age Group",
                     "Appointment Status"]
                )
                .size()
                .reset_index(name="Count")
            )

            fig_age = px.bar(
                age_status,
                x="Age Group",
                y="Count",
                color="Appointment Status",
                barmode="group",
                title="Client Status by Age Group"
            )

            st.plotly_chart(
                fig_age,
                use_container_width=True
            )

            col1, col2 = st.columns(2)

            with col1:

                appt_chart = (
                    df["Appointment Status"]
                    .value_counts()
                    .reset_index()
                )

                appt_chart.columns = [
                    "Status",
                    "Count"
                ]

                fig_appt = px.bar(
                    appt_chart,
                    x="Status",
                    y="Count",
                    title="Appointment Status"
                )

                st.plotly_chart(
                    fig_appt,
                    use_container_width=True
                )

            with col2:

                vl_chart = (
                    df["VL Status"]
                    .value_counts()
                    .reset_index()
                )

                vl_chart.columns = [
                    "Status",
                    "Count"
                ]

                fig_vl = px.pie(
                    vl_chart,
                    values="Count",
                    names="Status",
                    hole=0.5,
                    title="Viral Load Status"
                )

                st.plotly_chart(
                    fig_vl,
                    use_container_width=True
                )

        # ===============================
        # TAB 3: LINELISTS
        # ===============================

        with tab3:

            st.subheader(
                "Missed Appointment Linelist"
            )

            missed_df = df[
                df["Appointment Status"]
                != "Active"
            ]

            st.dataframe(
                missed_df,
                use_container_width=True
            )

            st.download_button(
                "Download Missed Appointment Linelist",
                data=missed_df.to_csv(
                    index=False
                ),
                file_name="missed_appointments.csv",
                mime="text/csv"
            )

            st.divider()

            st.subheader(
                "Clients Due For Viral Load Bleeding"
            )

            vl_due_df = df[
                df["VL Due"] == True
            ]

            st.dataframe(
                vl_due_df,
                use_container_width=True
            )

            st.download_button(
                "Download VL Due Linelist",
                data=vl_due_df.to_csv(
                    index=False
                ),
                file_name="vl_due.csv",
                mime="text/csv"
            )

            st.divider()

            st.subheader(
                "Complete Dataset"
            )

            st.dataframe(
                df,
                use_container_width=True
            )

    except Exception as e:

        st.error(str(e))