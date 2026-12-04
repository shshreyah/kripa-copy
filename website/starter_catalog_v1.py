"""Frozen starter range for shop migration 0004. Prices are example NPR per piece."""

ORIGINAL_PRODUCTS = (
    ("single", "Single Line School Copy", "school", "single", 60, 24, 20, "Small ruled exercise copy for everyday classroom work."),
    ("rough", "Kraft Rough Copy", "school", "plain", 60, 80, 35, "Plain practice copy with a kraft cover for rough work."),
    ("four", "Four Line English Copy", "school", "four", 65, 48, 40, "Four-line guides for early English handwriting practice."),
    ("two", "Two Line Handwriting Copy", "school", "two", 65, 48, 45, "Paired lines for letter height and handwriting spacing."),
    ("graph", "Graph Copy", "school", "graph", 70, 64, 55, "Fine grids for plotting graphs, charts and diagrams."),
    ("math", "Math Box Copy", "school", "math", 70, 80, 65, "Large square boxes for arithmetic and number work."),
    ("drawing", "A4 Drawing Copy", "school", "plain", 100, 40, 100, "Unruled A4 pages for pencil sketches and school projects."),
    ("ink-black", "Black Writing Ink, 30 mL", "stationery", "na", None, None, 80, "Black bottled writing ink for compatible refillable pens."),
    ("ink-blue", "Blue Writing Ink, 30 mL", "stationery", "na", None, None, 85, "Blue bottled writing ink for compatible refillable pens."),
    ("ledger", "Accounting Ledger Book", "register", "square", 80, 160, 200, "Hardbound ledger with columns for recording accounts."),
    ("register", "Office Record Register", "register", "single", 75, 120, 150, "Ruled hardbound register for office and school records."),
    ("spiral", "A4 Spiral Notebook", "spiral", "single", 80, 120, 180, "A4 ruled notebook with wire binding for notes and assignments."),
)

EXTRA_PRODUCTS = (
    ("long-copy", "Long Ruled Exercise Copy", "school", "single", 70, 96, 85, "Long-format ruled pages for school notes and homework."),
    ("a5-copy", "A5 Ruled Notebook", "school", "single", 70, 64, 60, "Compact ruled notebook for classroom notes and revision."),
    ("lab-record", "Science Practical Record Book", "school", "single", 75, 80, 115, "Alternating writing and diagram pages for practical work."),
    ("project-book", "School Project Book", "school", "plain", 80, 48, 95, "Blank sheets for project layouts, charts and diagrams."),
    ("scrapbook", "Colour Sheet Scrapbook", "stationery", "plain", 85, 32, 130, "Coloured sheets for cut-outs, collages and school projects."),
    ("sketch-pad", "A5 Spiral Sketch Pad", "spiral", "plain", 100, 48, 145, "Unruled sketch pages with a spiral binding and firm backing."),
    ("cashbook", "Cash Record Book", "register", "square", 75, 104, 160, "Columned pages for recording cash received and paid."),
    ("daybook", "Daily Transaction Book", "register", "square", 70, 80, 125, "Columned pages for daily entries and shop records."),
    ("attendance", "Class Attendance Register", "register", "square", 80, 120, 175, "A hardbound register with space for names and attendance marks."),
    ("stock-book", "Stock Record Register", "register", "square", 80, 144, 190, "A durable register for recording stock movements and counts."),
    ("exec-diary", "Executive Pocket Diary", "spiral", "single", 80, 96, 170, "A compact hard-cover diary with ruled pages and a ribbon marker."),
    ("memo-spiral", "Pocket Spiral Memo Book", "spiral", "single", 65, 64, 70, "Small spiral notebook for shopping lists and quick reminders."),
    ("geometry", "Student Geometry Box", "stationery", "na", None, None, 195, "A compact tin with basic instruments for geometry class."),
    ("pencils", "HB Pencil Set of 6", "stationery", "na", None, None, 90, "Six graphite pencils for daily writing and sketches."),
    ("eraser-set", "Eraser and Sharpener Set", "stationery", "na", None, None, 45, "A simple classroom set with an eraser and manual sharpener."),
    ("craft-paper", "Coloured Craft Paper Set", "stationery", "plain", 90, None, 75, "Assorted coloured paper for school displays and craft projects."),
)

STARTER_PRODUCTS = ORIGINAL_PRODUCTS + EXTRA_PRODUCTS
