from bs4 import BeautifulSoup
import pandas as pd
import os
from datetime import datetime
import re


# Telegram exports large chat histories into multiple HTML files.
# The exported messages are split across several files, so all files
# are processed and combined into a single dataset.
html_files = [
    "messages.html",
    "messages2.html",
    "messages3.html"
]


all_messages = []


# =========================
# Extract messages from HTML files
# =========================

for html_file in html_files:

    if not os.path.exists(html_file):
        print(f"File not found: {html_file}")
        continue


    # Read Telegram HTML export file
    with open(html_file, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")


    # Find all message elements in Telegram export structure
    for msg in soup.find_all("div", class_="message"):


        # =========================
        # Extract date and time
        # =========================

        date_div = msg.find(
            "div",
            class_="pull_right date details"
        )

        timestamp = ""

        if date_div:
            timestamp = date_div.get("title", "")


        date_obj = None
        date_only = None
        hour = None


        if timestamp:
            try:

                # Remove timezone information
                clean_ts = timestamp.split(" UTC")[0]

                date_obj = datetime.strptime(
                    clean_ts,
                    "%d.%m.%Y %H:%M:%S"
                )

                date_only = date_obj.date()
                hour = date_obj.hour


            except Exception:
                print("Date parsing error:", timestamp)



        # =========================
        # Extract message text
        # =========================

        message_div = msg.find(
            "div",
            class_="text"
        )


        if message_div:
            message_text = message_div.get_text(
                " ",
                strip=True
            )
        else:
            message_text = ""



        # Remove URLs
        message_text = re.sub(
            r'https?://\S+|www\.\S+',
            '',
            message_text
        )


        # Remove unnecessary characters
        message_text = re.sub(
            r'[^\w\s\u0600-\u06FF]',
            ' ',
            message_text
        )


        # Remove extra spaces
        message_text = re.sub(
            r'\s+',
            ' ',
            message_text
        ).strip()



        # =========================
        # Extract reactions
        # =========================

        reactions = []


        for reaction in msg.select(
            "span.reactions > span.reaction"
        ):

            emoji = reaction.select_one(
                "span.emoji"
            )

            count = reaction.select_one(
                "span.count"
            )


            emoji_text = (
                emoji.get_text(strip=True)
                if emoji else ""
            )


            count_text = (
                count.get_text(strip=True)
                if count else "0"
            )


            reactions.append(
                f"{emoji_text} {count_text}"
            )


        reaction_text = " | ".join(reactions)



        # Calculate total reactions
        numbers = []


        for c in msg.select(
            "span.reactions > span.reaction span.count"
        ):

            txt = c.get_text(strip=True)

            if txt.isdigit():
                numbers.append(int(txt))


        total_reactions = sum(numbers)



        # Store extracted message information
        all_messages.append(
            {
                "DateTime": date_obj,
                "Date": date_only,
                "Hour": hour,
                "Message": message_text,
                "Reactions": reaction_text,
                "Total Reactions": total_reactions
            }
        )



# =========================
# Create DataFrame
# =========================

df = pd.DataFrame(all_messages)


if df.empty:
    print("No messages found.")
    exit()



# =========================
# Feature Engineering
# =========================


# Calculate message length
df["Message Length"] = (
    df["Message"]
    .fillna("")
    .astype(str)
    .str.len()
)



# Count words in each message
df["Word Count"] = (
    df["Message"]
    .fillna("")
    .astype(str)
    .str.split()
    .str.len()
)



# Convert date format
df["Date"] = pd.to_datetime(
    df["Date"]
)



# Extract weekday
weekday_map = {

    "Monday": "Monday",
    "Tuesday": "Tuesday",
    "Wednesday": "Wednesday",
    "Thursday": "Thursday",
    "Friday": "Friday",
    "Saturday": "Saturday",
    "Sunday": "Sunday"

}


df["Weekday"] = (
    df["Date"]
    .dt.day_name()
    .map(weekday_map)
)



# Extract month
df["Month"] = (
    df["Date"]
    .dt.month
)



# Categorize messages by posting time
def get_time_block(hour):

    if pd.isna(hour):
        return ""


    hour = int(hour)


    if 0 <= hour < 6:
        return "Night"

    elif 6 <= hour < 12:
        return "Morning"

    elif 12 <= hour < 18:
        return "Afternoon"

    else:
        return "Evening"



df["Time_Block"] = (
    df["Hour"]
    .apply(get_time_block)
)



# Placeholder for future topic classification
df["Topic"] = ""



# Rearrange columns
df = df[
    [
        "Topic",
        "DateTime",
        "Date",
        "Month",
        "Weekday",
        "Time_Block",
        "Message",
        "Message Length",
        "Word Count",
        "Reactions",
        "Total Reactions"
    ]
]



# =========================
# Save processed dataset
# =========================


df.to_csv(
    "telegram_messages.csv",
    index=False,
    encoding="utf-8-sig"
)



try:

    df.to_excel(
        "telegram_messages_processed.xlsx",
        index=False,
        engine="openpyxl"
    )

    print("Excel file saved successfully")


except Exception as e:

    print("Excel save failed:", e)



print("Total messages:", len(df))
print("Saved: telegram_messages.csv")
print("Saved: telegram_messages_processed.xlsx")
