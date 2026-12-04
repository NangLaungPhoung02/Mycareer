PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,

    account_type TEXT NOT NULL
        CHECK (account_type IN ('job_seeker', 'employer')),

    phone TEXT,
    country TEXT,
    city TEXT,
    date_of_birth TEXT,
    gender TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_user_id INTEGER NOT NULL,
    company_name TEXT NOT NULL,
    website TEXT,
    country TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (owner_user_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,

    job_type TEXT NOT NULL
        CHECK (job_type IN ('Full-time', 'Part-time', 'Internship')),

    work_mode TEXT NOT NULL
        CHECK (work_mode IN ('Remote', 'On-site', 'Hybrid')),

    location TEXT,
    salary_min REAL CHECK (salary_min IS NULL OR salary_min >= 0),
    salary_max REAL CHECK (salary_max IS NULL OR salary_max >= 0),
    salary_currency TEXT DEFAULT 'USD',
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1)),

    posted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (company_id)
        REFERENCES companies(id)
        ON DELETE CASCADE,

    CHECK (
        salary_min IS NULL
        OR salary_max IS NULL
        OR salary_max >= salary_min
    )
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_seeker_id INTEGER NOT NULL,
    job_id INTEGER NOT NULL,

    status TEXT NOT NULL DEFAULT 'Applied'
        CHECK (
            status IN (
                'Applied',
                'Screening',
                'Interview',
                'Offer',
                'Rejected',
                'Withdrawn'
            )
        ),

    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,
    follow_up_date TEXT,

    FOREIGN KEY (job_seeker_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    FOREIGN KEY (job_id)
        REFERENCES jobs(id)
        ON DELETE CASCADE,

    UNIQUE (job_seeker_id, job_id)
);

CREATE TABLE IF NOT EXISTS saved_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    job_id INTEGER NOT NULL,
    saved_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id)
        REFERENCES users(id)
        ON DELETE CASCADE,

    FOREIGN KEY (job_id)
        REFERENCES jobs(id)
        ON DELETE CASCADE,

    UNIQUE (user_id, job_id)
);

CREATE INDEX IF NOT EXISTS idx_jobs_company_id
    ON jobs(company_id);

CREATE INDEX IF NOT EXISTS idx_applications_user_id
    ON applications(job_seeker_id);

CREATE INDEX IF NOT EXISTS idx_saved_jobs_user_id
    ON saved_jobs(user_id);