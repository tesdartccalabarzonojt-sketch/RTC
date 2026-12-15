"""Office registry.

Single source of truth for the RTC offices and the datasets each office owns.
Staff accounts are granted edit access per office, and the workspace cards
link to the matching dataset editor from this data (Open/Closed Principle).
"""

OFFICES = [
    {
        'key': 'monitoring',
        'name': 'Monitoring of Training Implementation',
        'short': 'Monitoring',
        'description': 'Training implementation records',
        'datasets': [
            {
                'key': 'monitoring',
                'label': 'Training implementation records',
                'columns': [
                    {
                        'key': 'slots',
                        'label': 'No. of Slots',
                        'help': 'Training capacity or number of slots allocated.',
                    },
                    {
                        'key': 'indicative_date',
                        'label': 'Indicative Date',
                        'help': 'Target training schedule.',
                    },
                    {
                        'key': 'implementation_date',
                        'label': 'Date of Implementation',
                        'help': 'Actual date conducted.',
                    },
                    {
                        'key': 'trainer',
                        'label': 'Trainer',
                        'help': 'Person responsible for delivering the training.',
                    },
                    {
                        'key': 'status',
                        'label': 'Status',
                        'help': 'Progress of implementation.',
                    },
                ],
            },
        ],
    },
    {
        'key': 'scholarship',
        'name': 'Scholarship Slots',
        'short': 'Scholarship',
        'description': 'Approved scholarship slot records',
        'datasets': [
            {
                'key': 'slots',
                'label': 'Approved scholarship slots',
                'columns': [
                    {
                        'key': 'qualification',
                        'label': 'Scholarship Program/Qualifications',
                        'help': 'Name of the scholarship program or qualification.',
                        'aliases': [
                            'Scholarship Program/Qualification',
                            'Scholarship Program',
                            'Qualification',
                            'Program/Qualification',
                        ],
                    },
                    {
                        'key': 'slots',
                        'label': 'No. of Slots',
                        'help': 'Number of available slots.',
                        'aliases': [
                            'Slots',
                            'No of Slots',
                            'Number of Slots',
                        ],
                    },
                ],
            },
        ],
    },
    {
        'key': 'learners',
        'name': 'Learner Records',
        'short': 'Learners',
        'description': 'Learner record registry',
        'datasets': [
            {'key': 'records', 'label': 'Learner records'},
        ],
    },
    {
        'key': 'programs',
        'name': 'Programs',
        'short': 'Programs',
        'description': 'Approved, implemented, and on-going programs',
        'datasets': [
            {
                'key': 'status',
                'label': 'Program status',
                'fields': [
                    {
                        'key': 'approved',
                        'label': 'Approved Programs',
                        'help': 'Number of approved programs.',
                    },
                    {
                        'key': 'implemented',
                        'label': 'Implemented Programs',
                        'help': 'Number of implemented programs.',
                    },
                    {
                        'key': 'ongoing',
                        'label': 'On-Going Programs',
                        'help': 'Number of on-going programs.',
                    },
                ],
            },
        ],
    },
    {
        'key': 'special-clients',
        'name': 'Special Clients',
        'short': 'Special Clients',
        'description': 'Special client groups and totals',
        'datasets': [
            {'key': 'datasets', 'label': 'Total No. of Special Client Beneficiaries'},
            {
                'key': 'client_groups',
                'label': 'Special client groups',
                'columns': [
                    {
                        'key': 'name',
                        'label': 'Name',
                        'help': 'Name of the special client group.',
                        'aliases': [
                            'Special Client',
                            'Special Clients',
                            'Client Group',
                            'Client Groups',
                            'List of Special Clients',
                            'Beneficiary',
                            'Beneficiaries',
                        ],
                    },
                    {
                        'key': 'enrolled',
                        'label': 'Enrolled',
                        'help': 'Number of enrolled beneficiaries for this group.',
                        'required': False,
                        'aliases': [
                            'No. of Enrolled',
                            'Total Enrolled',
                            'Number of Enrolled',
                        ],
                    },
                    {
                        'key': 'graduates',
                        'label': 'Graduates',
                        'help': 'Number of graduates for this group.',
                        'required': False,
                        'aliases': [
                            'No. of Graduates',
                            'Total Graduates',
                            'Number of Graduates',
                        ],
                    },
                ],
            },
        ],
    },
    {
        'key': 'assessment',
        'name': 'Assessment',
        'short': 'Assessment',
        'description': 'Competency assessment datasets',
        'datasets': [
            {'key': 'coverage', 'label': 'Assessment coverage'},
            {'key': 'count', 'label': 'No. of Assessed Qualifications'},
            {
                'key': 'dataset',
                'label': 'Assessed Qualifications',
                'columns': [
                    {
                        'key': 'qualification',
                        'label': 'QUALIFICATIONS',
                        'help': 'Name of the assessed qualification.',
                        'aliases': ['Qualification', 'Qualifications', 'Assessed Qualification', 'Assessed Qualifications', 'Program/Qualification'],
                    },
                    {
                        'key': 'year',
                        'label': 'Year of Assessment',
                        'help': 'Year the qualification was assessed.',
                        'aliases': ['Year', 'Assessment Year', 'Year of Audit', 'YEAR OF AUDIT'],
                        'required': False,
                    },
                ],
            },
            {
                'key': 'distribution',
                'label': 'Percentage Distribution',
                'columns': [
                    {
                        'key': 'year',
                        'label': 'Year',
                        'help': 'Assessment year or category.',
                        'aliases': ['Year of Assessment', 'Assessment Year', 'Year of Audit', 'Audit Year', 'Category'],
                    },
                    {
                        'key': 'count',
                        'label': 'No. of Qualifications',
                        'help': 'Number of assessed qualifications for the year.',
                        'aliases': ['No. Qualifications', 'No Qualifications', 'No of Qualifications', 'Number of Qualifications', 'Qualifications', 'Count', 'Total', 'NO. QUALIFICATIONS'],
                    },
                ],
            },
        ],
    },
    {
        'key': 'utpras',
        'name': 'UTPRAS',
        'short': 'UTPRAS',
        'description': 'UTPRAS program registration and recognition records',
        'datasets': [
            # Registered Programs
            {
                'key': 'registered_programs',
                'label': 'Certificate of training programs registered',
                'columns': [
                    {'key': 'program', 'label': 'Program Title', 'help': 'Registered training program title.', 'aliases': ['Program', 'Program Name', 'Qualification', 'Course', 'Title']},
                    {'key': 'status', 'label': 'Status (WTR/NTR)', 'help': 'Program status: WTR or NTR.', 'required': False, 'aliases': ['Status', 'WTR/NTR', 'WTR / NTR', 'Registration Status', 'Registration', 'CTPR', 'WTR', 'NTR']},
                ],
            },
            {
                'key': 'industry_sectors',
                'label': 'Industry sectors',
                'columns': [
                    {'key': 'sector', 'label': 'Industry Sector', 'help': 'Industry sector name.', 'aliases': ['Sector', 'Industry Sectors', 'Program Area']},
                    {'key': 'programs', 'label': 'No. of Programs', 'help': 'Number of registered programs in the sector.', 'required': False, 'aliases': ['Programs', 'No. of Programs', 'Count', 'Total']},
                ],
            },
            # MCC / RPL
            {
                'key': 'mcc_rpl',
                'label': 'MCC / RPL programs',
                'columns': [
                    {'key': 'program', 'label': 'Program Title', 'help': 'Program or qualification with MCC/RPL recognition.', 'aliases': ['PROGRAM TITLE', 'Program Title', 'Program', 'Qualification', 'Program/Qualification', 'Program Area']},
                    {'key': 'duration', 'label': 'Duration', 'help': 'Training duration.', 'required': False, 'aliases': ['DURATION', 'Training Duration']},
                    {'key': 'recognition_no', 'label': 'Recognition No. (MCC)', 'help': 'MCC or RPL recognition number.', 'required': False, 'aliases': ['RECOGNITION NO. (MCC)', 'Recognition No. (MCC)', 'Recognition No. (RPL)', 'Recognition No', 'Recognition Number', 'Registration No. (CTPR)', 'CTPR']},
                    {'key': 'certificate_status', 'label': 'Certificate Status', 'help': 'Recognition type (e.g., MCC, RPL).', 'required': False, 'aliases': ['Certificate Status', 'Certificate status', 'Status', 'Authority', 'Recognition Type', 'Type']},
                    {'key': 'date_issued', 'label': 'Date Issued', 'help': 'Date the recognition was issued.', 'required': False, 'aliases': ['DATE ISSUED', 'Date Issued', 'Issued Date', 'Date']},
                    {'key': 'reissued_date', 'label': 'Re-Issued Date', 'help': 'Date the recognition was re-issued.', 'required': False, 'aliases': ['RE-ISSUED DATE', 'Re-Issued Date', 'Reissued Date']},
                    {'key': 'validity_date', 'label': 'Validity Date', 'help': 'Date the recognition expires.', 'required': False, 'aliases': ['VALIDITY DATE', 'Validity Date', 'Valid Until']},
                ],
            },
            {
                'key': 'mcc',
                'label': 'MCC dataset',
                'columns': [
                    {'key': 'number', 'label': 'No.', 'help': 'Record number.', 'required': False, 'aliases': ['NO.', 'No', 'Number', '#']},
                    {'key': 'program', 'label': 'Qualification Title', 'help': 'MCC qualification title.', 'aliases': ['QUALIFICATION TITLE', 'Qualification Title', 'PROGRAM TITLE', 'Program Title', 'Program', 'Qualification', 'Program/Qualification', 'Program Area']},
                    {'key': 'date_issued', 'label': 'Date Issued', 'help': 'Date the MCC recognition was issued.', 'required': False, 'aliases': ['DATE ISSUED', 'Date Issued', 'Issued Date', 'Date']},
                ],
            },
            {
                'key': 'rpl',
                'label': 'RPL dataset',
                'columns': [
                    {'key': 'number', 'label': 'No.', 'help': 'Record number.', 'required': False, 'aliases': ['NO.', 'No', 'Number', '#']},
                    {'key': 'program', 'label': 'Qualification Title', 'help': 'RPL qualification title.', 'aliases': ['QUALIFICATION TITLE', 'Qualification Title', 'Program Title', 'PROGRAM TITLE', 'Program', 'Qualification', 'Program/Qualification', 'Program Area']},
                    {'key': 'certificate_authority', 'label': 'Certificate of Authority', 'help': 'Certificate of authority / recognition details.', 'required': False, 'aliases': ['CERTIFICATE OF AUTHORITY', 'Certificate of Authority', 'Certificate Status', 'Certificate status', 'Authority', 'Recognition Type', 'Type', 'Status']},
                ],
            },
            # Registered Diploma
            {
                'key': 'registered_diploma',
                'label': 'Registered Diploma records',
                'columns': [
                    {'key': 'program', 'label': 'Program Title', 'help': 'Registered diploma program title.', 'aliases': ['Program', 'PROGRAM TITLE', 'Program Title', 'Diploma Program', 'Diploma', 'Qualification', 'Course']},
                    {'key': 'duration', 'label': 'Duration', 'help': 'Program duration.', 'required': False, 'aliases': ['DURATION', 'Duration', 'Training Duration']},
                    {'key': 'registration_no', 'label': 'Registration No. (CTPR)', 'help': 'CTPR/registration number.', 'required': False, 'aliases': ['REGISTRATION NO. (CTPR)', 'Registration No. (CTPR)', 'Registration No. (WTR/CTPR/NTR)', 'Registration No. (WTR/ CTPR/ NTR)', 'Registration No', 'Registration No.', 'Registration Number', 'CTPR', 'CTPR No', 'CTPR No.']},
                    {'key': 'date_issued', 'label': 'Date Issued', 'help': 'Date the registration was issued.', 'required': False, 'aliases': ['DATE ISSUED', 'Date Issued', 'Date', 'Issued Date']},
                ],
            },
            # Backward-compatible datasets (existing Compliance Audit / old workbook)
            {'key': 'coverage', 'label': 'Audit coverage'},
            {'key': 'count', 'label': 'No. of Audited Qualifications'},
            {
                'key': 'dataset',
                'label': 'Audited Qualifications in UTPRAS',
                'columns': [
                    {'key': 'qualification', 'label': 'QUALIFICATIONS', 'help': 'Name of the audited qualification.', 'aliases': ['Qualification', 'Qualifications', 'Audited Qualification', 'Audited Qualifications', 'Program/Qualification']},
                    {'key': 'year', 'label': 'Year of Audit', 'help': 'Year the qualification was audited.', 'aliases': ['Year', 'Audit Year', 'YEAR OF AUDIT'], 'required': False},
                ],
            },
            {
                'key': 'distribution',
                'label': 'Percentage Distribution',
                'columns': [
                    {'key': 'year', 'label': 'Year', 'help': 'Audit year or category.', 'aliases': ['Year of Audit', 'Audit Year', 'Category']},
                    {'key': 'count', 'label': 'No. of Qualifications', 'help': 'Number of audited qualifications for the year.', 'aliases': ['No. Qualifications', 'No Qualifications', 'No of Qualifications', 'Number of Qualifications', 'Count', 'Total', 'NO. QUALIFICATIONS']},
                ],
            },
        ],
    },
    {
        'key': 'job-linkages',
        'name': 'Job Linkages',
        'short': 'Job Linkages',
        'description': 'Employment connections',
        'datasets': [],
    },
    {
        'key': 'admin',
        'name': 'Admin',
        'short': 'Admin',
        'description': 'System administration',
        'datasets': [],
    },
    {
        'key': 'rtc-meet',
        'name': 'RTC Meet',
        'short': 'RTC Meet',
        'description': 'Meetings and action items',
        'datasets': [],
    },
]

OFFICE_INDEX = {office['key']: office for office in OFFICES}
DATASET_INDEX = {
    (office['key'], dataset['key']): dict(dataset, office=office['key'])
    for office in OFFICES
    for dataset in office['datasets']
}

OFFICE_KEYS = tuple(OFFICE_INDEX)


def get_office(office_key):
    """Return the office config for a key, or `None`."""
    return OFFICE_INDEX.get(office_key)


def get_dataset(office_key, dataset_key):
    """Return the dataset config for an office/dataset pair, or `None`."""
    return DATASET_INDEX.get((office_key, dataset_key))


def office_keys():
    """Return every known office key."""
    return OFFICE_KEYS


def office_choices():
    """Return `(key, name)` pairs for form choices."""
    return [(office['key'], office['name']) for office in OFFICES]
