import sqlite3

conn = sqlite3.connect("ai_saas.db")
cur = conn.cursor()

# ?? Check existing columns
cur.execute("PRAGMA table_info(job_applications)")
columns = [row[1] for row in cur.fetchall()]

# ?? Add match_score_percent if not exists
if "match_score_percent" not in columns:
    cur.execute("""
        ALTER TABLE job_applications
        ADD COLUMN match_score_percent REAL DEFAULT 0
    """)
    print("? match_score_percent column added")
else:
    print("?? match_score_percent column already exists")

conn.commit()
conn.close()

print("? Database update complete")



# import sqlite3

# conn = sqlite3.connect("ai_saas.db")
# cur = conn.cursor()

# cur.execute("""
# CREATE TABLE job_posts (
#     id INTEGER PRIMARY KEY,
#     source TEXT,
#     country TEXT,
#     job_title_raw TEXT,
#     job_title_normalized TEXT,
#     job_category TEXT,
#     seniority TEXT,
#     city TEXT,
#     province TEXT,
#     email TEXT,
#     phone TEXT,
#     job_data TEXT,
#     post_url TEXT NOT NULL UNIQUE,
#     created_at DATETIME
# )
# """)

# import sqlite3

# conn = sqlite3.connect("ai_saas.db")
# cur = conn.cursor()

# # ?? is_deleted column
# cur.execute("""
# ALTER TABLE resumes
# ADD COLUMN is_deleted BOOLEAN DEFAULT 0
# """)

# # ?? deleted_at column
# cur.execute("""
# ALTER TABLE resumes
# ADD COLUMN deleted_at DATETIME
# """)

# conn.commit()
# conn.close()

# print("? Soft delete fields added successfully")


import sqlite3
from datetime import datetime

DB_PATH = "ai_saas.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# 1?? Get all users who have resumes
cur.execute("""
SELECT DISTINCT user_id
FROM resumes
WHERE is_deleted = 0
""")

users = cur.fetchall()

for (user_id,) in users:
    # 2?? Get all resumes of user (newest first)
    cur.execute("""
    SELECT id
    FROM resumes
    WHERE user_id = ?
      AND is_deleted = 0
    ORDER BY uploaded_at DESC
    """, (user_id,))

    resumes = cur.fetchall()

    # 3?? Keep first (latest), soft delete rest
    for resume_id_tuple in resumes[1:]:
        resume_id = resume_id_tuple[0]

        cur.execute("""
        UPDATE resumes
        SET is_deleted = 1,
            deleted_at = ?
        WHERE id = ?
        """, (datetime.utcnow(), resume_id))

conn.commit()
conn.close()

print("? Old resumes soft-deleted. Latest resume per user preserved.")


# import sqlite3

# conn = sqlite3.connect("ai_saas.db")
# cur = conn.cursor()

# cur.execute("""
# CREATE TABLE job_posts (
#     id INTEGER PRIMARY KEY,
#     source TEXT,
#     country TEXT,
#     job_title_raw TEXT,
#     job_title_normalized TEXT,
#     job_category TEXT,
#     seniority TEXT,
#     city TEXT,
#     province TEXT,
#     email TEXT,
#     phone TEXT,
#     job_data TEXT,
#     post_url TEXT NOT NULL UNIQUE,
#     created_at DATETIME
# )
# """)

# import sqlite3

# conn = sqlite3.connect("ai_saas.db")
# cur = conn.cursor()

# # ?? is_deleted column
# cur.execute("""
# ALTER TABLE resumes
# ADD COLUMN is_deleted BOOLEAN DEFAULT 0
# """)

# # ?? deleted_at column
# cur.execute("""
# ALTER TABLE resumes
# ADD COLUMN deleted_at DATETIME
# """)

# conn.commit()
# conn.close()

# print("? Soft delete fields added successfully")


import sqlite3
from datetime import datetime

DB_PATH = "ai_saas.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# 1?? Get all users who have resumes
cur.execute("""
SELECT DISTINCT user_id
FROM resumes
WHERE is_deleted = 0
""")

users = cur.fetchall()

for (user_id,) in users:
    # 2?? Get all resumes of user (newest first)
    cur.execute("""
    SELECT id
    FROM resumes
    WHERE user_id = ?
      AND is_deleted = 0
    ORDER BY uploaded_at DESC
    """, (user_id,))

    resumes = cur.fetchall()

    # 3?? Keep first (latest), soft delete rest
    for resume_id_tuple in resumes[1:]:
        resume_id = resume_id_tuple[0]

        cur.execute("""
        UPDATE resumes
        SET is_deleted = 1,
            deleted_at = ?
        WHERE id = ?
        """, (datetime.utcnow(), resume_id))

conn.commit()
conn.close()

print("? Old resumes soft-deleted. Latest resume per user preserved.")
