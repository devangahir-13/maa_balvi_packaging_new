"""Sample / demo data used by seed.py.  Everything here is FICTIONAL SAMPLE DATA for development.
Replace company details, prices, team, testimonials and travel data with real information before going live."""

DEMO_ADMIN = {"full_name": "Site Administrator", "email": "admin@maabalvipackaging.com", "password": "Admin@123", "phone": "+91 00000 00000"}
DEMO_CUSTOMER = {"full_name": "Demo Customer", "email": "customer@example.com", "password": "Customer@123", "phone": "+91 98765 43210",
                 "company": "Sample Foods Pvt. Ltd."}

CATEGORIES = [  # name, icon, description
    ("Automatic Packaging Machine", "fa-robot", "Fully automatic form-fill-seal lines for high-volume, consistent packaging."),
    ("Semi-Automatic Packaging Machine", "fa-hand", "Operator-assisted machines that balance cost and output for growing businesses."),
    ("Pouch Packing Machine", "fa-box-open", "Pillow, gusseted and stand-up pouch machines for snacks, spices and grains."),
    ("Liquid Filling Machine", "fa-droplet", "Accurate volumetric filling for oils, sauces, juices and chemicals."),
    ("Powder Packing Machine", "fa-wind", "Auger-filler machines for spices, flour, detergents and fine powders."),
    ("Granule Packing Machine", "fa-seedling", "Multi-head and volumetric cup fillers for rice, sugar, seeds and pulses."),
    ("Vacuum Packaging Machine", "fa-compress", "Chamber and nozzle vacuum sealers for extended shelf life."),
    ("Sealing Machine", "fa-fire-flame-simple", "Band, impulse and continuous sealers for bags and pouches."),
    ("Shrink Wrapping Machine", "fa-layer-group", "L-sealer and tunnel shrink systems for bundles and cartons."),
    ("Bottle Filling Machine", "fa-bottle-water", "Rotary and in-line filling, capping and labelling solutions."),
    ("Weighing and Filling Machine", "fa-weight-scale", "Multi-head combination weighers with high-precision load cells."),
    ("Industrial Packaging Equipment", "fa-industry", "Conveyors, strapping, carton sealers and supporting line equipment."),
]

# code, name, category index, short, description, capacity, speed, power, dimensions, weight, material, price, availability, featured, specs
PRODUCTS = [
    ("MBP-APM-100", "Automatic Form-Fill-Seal Machine", 0, "Fully automatic vertical FFS machine with PLC control and touch-screen HMI.",
     "The MB-A100 forms, fills and seals pillow pouches in one continuous cycle. A servo-driven film pull system and PLC ensure accurate bag length and repeatable seals, while the tool-less changeover keeps downtime low across product variants.",
     "Up to 60 packs/min", "30-60 pouches/min", "3.5 kW, 3-phase 415 V", "1450 x 1100 x 1900 mm", "620 kg", "SS 304 contact parts, powder-coated MS frame", 485000, "In Stock", 1,
     [("Pouch width", "60-200 mm"), ("Pouch length", "80-300 mm"), ("Film type", "Laminated / BOPP / PE"), ("Control", "PLC with 7-inch touch HMI"), ("Air requirement", "6 bar, 0.4 m3/min")]),
    ("MBP-SAP-200", "Semi-Automatic Packing Station", 1, "Compact operator-assisted packing station for small and medium batches.",
     "Designed for start-ups and job-work units, the MB-S200 offers foot-pedal operation, adjustable fill volume and a robust sealing jaw. It is easy to clean and quick to train operators on.",
     "Up to 20 packs/min", "10-20 packs/min", "1.2 kW, single phase 230 V", "900 x 700 x 1300 mm", "180 kg", "SS 304, food-grade polymer", 165000, "In Stock", 0,
     [("Fill range", "50 g - 1 kg"), ("Operation", "Foot pedal"), ("Seal type", "Impulse"), ("Voltage", "230 V, 50 Hz")]),
    ("MBP-PPM-300", "Pouch Packing Machine", 2, "Servo-driven pouch machine for snacks, spices and grains.",
     "Delivers precise pouch dimensions with a servo film feed, photo-eye registration and optional date coder. Fit a multihead weigher or auger filler as required.",
     "Up to 70 pouches/min", "35-70 pouches/min", "4 kW, 3-phase 415 V", "1500 x 1200 x 2000 mm", "700 kg", "SS 304 / SS 316 optional", 540000, "Made to Order", 1,
     [("Pouch style", "Pillow, gusset, 3-side seal"), ("Registration", "Photo-eye"), ("Coding", "Optional thermal-transfer coder"), ("Warranty", "12 months")]),
    ("MBP-LFM-400", "Automatic Liquid Filling Machine", 3, "Piston filler for oils, sauces, shampoos and chemicals.",
     "Four-head volumetric piston filler with anti-drip nozzles. Quick-release product contact parts allow full clean-down in minutes. Suitable for viscous and free-flowing liquids.",
     "Up to 1,800 bottles/hr (500 ml)", "20-30 fills/min", "2.2 kW, 3-phase 415 V", "2200 x 900 x 1800 mm", "480 kg", "SS 304 / SS 316L contact parts", 395000, "In Stock", 1,
     [("Filling heads", "4"), ("Fill range", "100 ml - 1 L"), ("Accuracy", "+/- 1 %"), ("Viscosity", "Up to 5,000 cP")]),
    ("MBP-PWD-500", "Auger Powder Packing Machine", 4, "Dust-controlled auger filling for spices, flour and detergent.",
     "The MB-W500 combines an auger filler with a vertical FFS unit and dust extraction ports. Servo-driven auger gives accurate dosing from 10 g to 1 kg.",
     "Up to 45 packs/min", "25-45 packs/min", "3 kW, 3-phase 415 V", "1400 x 1000 x 2100 mm", "560 kg", "SS 304 contact parts", 125000, "Made to Order", 1,
     [("Dosing", "Servo auger"), ("Fill range", "10 g - 1 kg"), ("Hopper volume", "50 L"), ("Dust control", "Extraction ports")]),
    ("MBP-GPM-600", "Granule Packing Machine", 5, "Volumetric cup filler for rice, sugar, seeds and pulses.",
     "A 10-cup volumetric filler on a robust FFS frame, ideal for free-flowing granules. Fast adjustment of cup volume keeps changeovers simple.",
     "Up to 50 packs/min", "20-50 packs/min", "3 kW, 3-phase 415 V", "1350 x 1050 x 2050 mm", "540 kg", "SS 304 contact parts", 455000, "In Stock", 0,
     [("Filling", "10-cup volumetric"), ("Fill range", "100 g - 2 kg"), ("Film width", "Up to 320 mm")]),
    ("MBP-VPM-700", "Chamber Vacuum Packaging Machine", 6, "Double-chamber vacuum sealer for meat, dry fruits and ready meals.",
     "Delivers deep vacuum with optional gas flush. Digital controller stores recipes for repeatable results, and the stainless chamber is easy to wipe down.",
     "Up to 6 cycles/min", "4-6 cycles/min", "1.5 kW, single phase 230 V", "1100 x 650 x 950 mm", "210 kg", "SS 304 body and chamber", 285000, "In Stock", 0,
     [("Chamber size", "520 x 420 x 100 mm"), ("Pump", "20 m3/hr oil pump"), ("Gas flush", "Optional"), ("Seal bars", "Dual, 500 mm")]),
    ("MBP-SLM-800", "Continuous Band Sealing Machine", 7, "Continuous band sealer for pouches and bags with date coding.",
     "A horizontal/vertical convertible band sealer with adjustable speed, temperature control and integrated embossing coder. Handles laminated pouches and PE bags.",
     "Up to 12 m/min", "0-12 m/min", "0.8 kW, single phase 230 V", "1000 x 450 x 1000 mm", "95 kg", "MS powder-coated, SS 304 conveyor", 78000, "In Stock", 0,
     [("Seal width", "10 mm"), ("Max load", "3 kg"), ("Temperature", "0-300 deg C")]),
    ("MBP-SWM-900", "Shrink Wrapping Machine with Tunnel", 8, "L-sealer with heat tunnel for cartons, bottles and bundles.",
     "A semi-automatic L-sealer coupled with a hot-air shrink tunnel gives crisp, tight wraps on POF and PVC film. Adjustable conveyor speed suits a wide range of products.",
     "Up to 25 packs/min", "10-25 packs/min", "6 kW, 3-phase 415 V", "1800 x 750 x 1500 mm", "260 kg", "MS powder-coated, SS 304 tunnel", 215000, "Made to Order", 1,
     [("Sealing area", "450 x 550 mm"), ("Tunnel size", "1200 x 450 x 250 mm"), ("Film", "POF / PVC"), ("Tunnel heat", "Up to 220 deg C")]),
    ("MBP-BFM-1000", "Rotary Bottle Filling Machine", 9, "Rotary filling and capping machine for beverages and edible oil.",
     "Combines gravity/pressure fillers with a capping head on a rotary platform. Vibration-free operation and bottle-less-no-fill sensors protect product and reduce wastage.",
     "Up to 3,000 bottles/hr", "30-50 bottles/min", "3.7 kW, 3-phase 415 V", "2400 x 1400 x 1900 mm", "950 kg", "SS 304 / SS 316L contact parts", None, "Made to Order", 0,
     [("Filling heads", "12"), ("Bottle size", "200 ml - 2 L"), ("Capping", "ROPP / screw cap")]),
    ("MBP-WFM-1100", "Multihead Weighing & Filling Machine", 10, "10-head combination weigher for accurate, high-speed dosing.",
     "Maximises yield with +/-0.5 g accuracy on snack and granular products. Integrates with any vertical FFS machine through a standard signal interface.",
     "Up to 80 weighments/min", "40-80 weighments/min", "1 kW, single phase 230 V", "1300 x 1300 x 1400 mm", "340 kg", "SS 304, food-grade contact parts", 690000, "In Stock", 1,
     [("Heads", "10"), ("Weight range", "10-1500 g"), ("Accuracy", "+/- 0.5 g"), ("Hopper", "1.6 L each")]),
    ("MBP-IPE-1200", "Carton Sealing & Strapping Line", 11, "End-of-line carton sealer, strapper and roller conveyor set.",
     "A robust end-of-line package: adjustable carton sealer, semi-automatic strapping machine and powered roller conveyors. Speeds up dispatch and secures cartons for transport.",
     "Up to 15 cartons/min", "8-15 cartons/min", "2.5 kW, 3-phase 415 V", "3000 x 900 x 1400 mm", "420 kg", "MS powder-coated frame, rubber belts", 190000, "In Stock", 0,
     [("Carton size", "150-500 mm wide"), ("Strap", "PP 5-15 mm"), ("Conveyor length", "3 m")]),
]

PRODUCT_PHOTOS = {'MBP-APM-100': 'mbp-apm-100.jpg', 'MBP-SAP-200': 'mbp-sap-200.png', 'MBP-PPM-300': 'mbp-ppm-300.jpg', 'MBP-LFM-400': 'mbp-lfm-400.png', 'MBP-PWD-500': 'mbp-pwd-500.jpeg', 'MBP-GPM-600': 'mbp-gpm-600.webp', 'MBP-VPM-700': 'mbp-vpm-700.webp', 'MBP-SLM-800': 'mbp-slm-800.png', 'MBP-SWM-900': 'mbp-swm-900.jpg', 'MBP-BFM-1000': 'mbp-bfm-1000.png', 'MBP-WFM-1100': 'mbp-wfm-1100.png', 'MBP-IPE-1200': 'mbp-ipe-1200.webp'}  # product code -> file in app/static/images/photos/products/

SERVICES = [
    ("Machine Installation", "fa-screwdriver-wrench", "Professional on-site installation and commissioning.", "Our engineers install, level, wire and commission every machine at your plant, run trial batches with your product and sign off against agreed performance parameters."),
    ("Machine Maintenance", "fa-gears", "Preventive maintenance plans that keep your line running.", "Scheduled inspections, lubrication, wear-part replacement and calibration reduce breakdowns and extend the life of your equipment. Annual maintenance contracts available."),
    ("Repair Services", "fa-toolbox", "Fast diagnosis and repair of packaging machinery.", "Whether it is a heating element, servo drive or PLC fault, our technicians diagnose and repair quickly - including machines not manufactured by us."),
    ("Technical Support", "fa-headset", "Phone and remote support for operators and maintenance teams.", "Get help with settings, recipes, troubleshooting and film or product changeovers from experienced support engineers."),
    ("Spare Parts", "fa-cubes", "Genuine spare parts and consumables.", "Sealing jaws, heaters, belts, sensors, PLC modules and more, available ex-stock for our standard machines and made to order for special parts."),
    ("Machine Customisation", "fa-pen-ruler", "Machines engineered around your product and plant.", "From special hoppers and coders to integration with existing conveyors, we design customised packaging solutions matched to your product and space."),
    ("Operator Training", "fa-chalkboard-user", "Hands-on training for operators and maintenance staff.", "Structured training covers safe operation, cleaning, changeovers and basic troubleshooting, delivered at your plant or ours."),
    ("After-Sales Support", "fa-handshake-angle", "Warranty, upgrades and long-term service.", "Dedicated after-sales support covers warranty service, upgrades and performance reviews so your investment keeps delivering."),
]

INDUSTRIES = [
    ("Food Industry", "fa-bowl-food", "Snacks, spices, grains, dry fruits and ready-to-eat products packed hygienically."),
    ("Pharmaceutical Industry", "fa-pills", "Accurate, clean packaging for powders, granules and sachets."),
    ("Chemical Industry", "fa-flask", "Corrosion-resistant machines for fertilisers, detergents and industrial chemicals."),
    ("Agriculture Industry", "fa-wheat-awn", "Seeds, pulses, grains and fertiliser packed efficiently in bulk and retail sizes."),
    ("FMCG Industry", "fa-cart-shopping", "High-speed, flexible lines for fast-moving consumer goods."),
    ("Beverage Industry", "fa-glass-water", "Filling, capping and wrapping solutions for juices, water and soft drinks."),
    ("Cosmetic Industry", "fa-spray-can-sparkles", "Precise filling of creams, lotions and liquids with clean finishes."),
    ("Industrial Manufacturing", "fa-industry", "End-of-line packaging, strapping and carton sealing for manufactured goods."),
]

TESTIMONIALS = [
    ("Devang Maru", "MAA BALVI PACKAGING", "Owner", "The MB-P300 doubled our daily output and the after-sales team trained our operators within two days. Excellent build quality.", 5),
    ("Paresh Maru", "MAA BALVI PACKAGING", "Operations Head", "Reliable machines and honest advice. The granule packer has run for months with almost no downtime.", 5),
]

GALLERY = [  # title, category, file in app/static/images/photos/gallery/, description
    ('Automatic FFS machine on the shop floor', 'machine', 'g1.jpg', 'MB-A100 during final assembly.'),
    ('Multihead weigher with FFS unit', 'machine', 'g2.jpg', 'Integrated weighing and packing line.'),
    ('Rotary bottle filler', 'machine', 'g3.png', '12-head rotary filler during testing.'),
    ('Fabrication workshop', 'factory', 'g4.webp', 'CNC bending and welding section.'),
    ('Assembly bay', 'factory', 'g5.webp', 'Machines under assembly.'),
    ('Quality inspection area', 'factory', 'g6.webp', 'Final inspection and trial run.'),
    ('Laser cutting of stainless steel', 'process', 'g7.png', 'Precision-cut SS 304 sheet parts.'),
    ('Electrical panel wiring', 'process', 'g8.png', 'PLC panel built and tested in-house.'),
    ('Granule Packing Machine', 'project', 'g9.webp', 'Commissioning of a pouch line.'),
    ('Turnkey packaging line', 'project', 'g10.jpg', 'Filling, sealing and cartoning line.'),
    ('Automatic Packaging Machine', 'machine', 'g11.png', ''),
]

TEAM = [("Rakesh Patel", "Managing Director", "Leads the company with 20+ years in packaging machinery."), ("Meera Shah", "Head of Engineering", "Designs and validates every new machine."),
        ("Vikram Joshi", "Quality Manager", "Ensures every machine passes full trial runs before dispatch."), ("Anita Desai", "Customer Success Lead", "Manages installation, training and after-sales support.")]

FAQS = [
    ("How do I request a quotation?", "Add machines to your enquiry list or use the Get a Quote button, fill in the enquiry form and our team will respond with a quotation, usually within one working day."),
    ("Can machines be customised for my product?", "Yes. We customise hoppers, fillers, coders and sizes. Describe your product and target output in the enquiry form."),
    ("What is the warranty period?", "Standard machines carry a 12-month warranty against manufacturing defects. Terms are stated in your quotation."),
    ("Do you provide installation and training?", "Yes. Installation, commissioning and operator training are available at your plant."),
    ("What are the delivery times?", "In-stock machines ship within days; made-to-order machines typically take 4-8 weeks depending on specifications."),
    ("Do you supply spare parts?", "Yes - genuine spare parts are available for all our machines. Use the Services page to place a spare-parts enquiry."),
]

ANNOUNCEMENTS = [("New MB-M1100 multihead weigher launched", "Faster, more accurate weighing for snacks and granules. Enquire now for demo slots.", 20),
                 ("Annual maintenance contracts open", "Book preventive maintenance for your line before the festive production season.", 45),
                 ("Visit us at the packaging expo", "Meet our engineers and see live machine demonstrations at our stall.", 75)]

STATS = "15+|Years of experience|fa-calendar-check\n500+|Machines delivered|fa-boxes-packing\n350+|Happy clients|fa-people-group\n12|Machine categories|fa-layer-group"

SETTINGS = [  # key, label, group, input_type, value
    ("company_name", "Company name", "settings", "text", "Maa Balvi Packaging"),
    ("tagline", "Tagline", "settings", "text", "Maa Balvi Packaging"),
    ("address", "Office address", "settings", "textarea", "Survey No. 402, Umakant Pandit Udhyog Nagar, Gulabwadi Main Road, Jamuna Park, Mavadi Industrial Area, Mavdi, Rajkot, Gujarat 360004"),
    ("phone", "Contact number", "settings", "text", "+91 70966 65521"),
    ("email", "Contact email", "settings", "text", "info@maabalvipackaging.com"),
    ("business_hours", "Business hours", "settings", "text", "Mon - Sat: 9:00 AM - 6:00 PM (Sunday closed)"),
    ("map_lat", "Map latitude", "settings", "text", "22.3039"),
    ("map_lng", "Map longitude", "settings", "text", "70.8022"),
    ("facebook_url", "Facebook URL (optional)", "settings", "text", ""),
    ("linkedin_url", "LinkedIn URL (optional)", "settings", "text", ""),
    ("instagram_url", "Instagram URL (optional)", "settings", "text", ""),
    ("hero_title", "Home hero title", "content", "text", "Advanced Packaging Machinery Solutions"),
    ("hero_text", "Home hero text", "content", "textarea", "Maa Balvi Packaging designs and manufactures reliable, high-performance packaging machines for food, pharma, chemical, agro and FMCG industries - backed by installation, training and lifetime support."),
    ("about_intro", "About - introduction", "content", "textarea", "Maa Balvi Packaging is a packaging machinery manufacturer committed to helping businesses pack faster, cleaner and more profitably. We combine sound engineering, quality materials and responsive service to deliver machines that run day after day."),
    ("about_history", "About - company history", "content", "textarea", "Founded as a small fabrication workshop, the company grew by listening to customers and solving real packaging problems. Over the years we expanded our range from simple sealers to fully automatic form-fill-seal lines, and built an in-house team for design, electrical, quality and service. (Sample text - replace with your real history.)"),
    ("mission", "Mission", "content", "textarea", "To deliver dependable packaging machinery and service that help our customers improve productivity, product quality and profitability."),
    ("vision", "Vision", "content", "textarea", "To be India's most trusted partner for packaging automation, known for quality, innovation and integrity."),
    ("values", "Company values (one per line: Title|Description|icon)", "content", "textarea",
     "Quality First|Every machine is tested before it leaves our factory.|fa-award\nIntegrity|Honest advice, transparent pricing and on-time delivery.|fa-scale-balanced\nInnovation|Continuous improvement of our designs and controls.|fa-lightbulb\nCustomer Care|Support that continues long after installation.|fa-heart"),
    ("capabilities", "Manufacturing capabilities (one per line)", "content", "textarea",
     "CNC laser cutting and bending of stainless steel\nPrecision machining and welding (TIG/MIG)\nIn-house electrical panel and PLC programming\nFull trial runs with customer product\nCustom design and prototyping"),
    ("quality_assurance", "Quality assurance", "content", "textarea", "Our quality process covers incoming material inspection, in-process checks, electrical safety tests and a documented trial run for every machine. Food-contact parts are made from SS 304/316 and finished for easy cleaning."),
    ("infrastructure", "Infrastructure", "content", "textarea", "Our facility includes a fabrication shop, machining bay, assembly hall, electrical panel section, testing area and spare-parts store - everything needed to build and support machines under one roof. (Sample text.)"),
    ("why_choose", "Why choose us (one per line: Title|Description|icon)", "content", "textarea",
     "Robust Engineering|Heavy-duty frames and food-grade stainless steel parts.|fa-shield-halved\nCustom Solutions|Machines tailored to your product, speed and budget.|fa-sliders\nFast Support|Quick response for spares, service and troubleshooting.|fa-bolt\nTransparent Pricing|Clear quotations with no hidden costs.|fa-file-invoice-dollar"),
    ("stats", "Company statistics (one per line: Value|Label|icon) - SAMPLE FIGURES", "content", "textarea", STATS),
    ("achievements", "Achievements (one per line)", "content", "textarea", "ISO-aligned quality processes (sample)\nHundreds of machines running across India (sample)\nRepeat orders from long-term customers (sample)"),
    ("process_steps", "How we work (one per line: Title|Description|icon)", "content", "textarea",
     "Enquiry & Requirement|Tell us your product, pack size and target output.|fa-comments\nDesign & Quotation|We recommend a machine and send a detailed quotation.|fa-drafting-compass\nManufacturing|Fabrication, assembly and wiring in our own workshop.|fa-industry\nTrial & Quality Check|Every machine is test-run with your product.|fa-clipboard-check\nDelivery & Installation|On-site installation, commissioning and operator training.|fa-truck-fast\nAfter-Sales Support|Spares, maintenance and technical help whenever needed.|fa-headset"),
    ("footer_text", "Footer text", "content", "textarea", "Designing and building packaging machinery you can rely on."),
]


# Sample enquiries: name, company, email, phone, items [(product index, qty)], budget, message, status, days_ago, linked to demo customer?
ENQUIRIES = [
    ("Rakesh Mehta", "Sunrise Namkeen Works", "rakesh@example.com", "+91 98250 11111", [(2, 2)], "₹5 – 10 Lakh", "Need two pouch machines for namkeen packing, 100 g and 250 g packs.", "Completed", 150, False),
    ("Kavita Rao", "GreenLeaf Agro Industries", "kavita@example.com", "+91 98250 22222", [(5, 1)], "₹10 – 25 Lakh", "Looking for a granule packer for seeds, 500 g and 1 kg.", "Approved", 110, False),
    ("Imran Qureshi", "SpiceRoute Foods", "imran@example.com", "+91 98250 33333", [(4, 1)], "₹5 – 10 Lakh", "Powder packing for masala, dust control is important.", "Quotation Sent", 85, False),
    ("Neha Trivedi", "PureDrop Beverages", "neha@example.com", "+91 98250 44444", [(9, 1)], "Above ₹50 Lakh", "Bottle filling line for 500 ml and 1 L bottles.", "Under Review", 60, False),
    ("Harshad Bhatt", "Bhatt Oil Mills", "harshad@example.com", "+91 98250 55555", [(3, 1)], "₹10 – 25 Lakh", "Liquid filling machine for edible oil pouches/bottles.", "New", 40, False),
    ("Demo Customer", "Sample Foods Pvt. Ltd.", "customer@example.com", "+91 98765 43210", [(0, 1), (10, 1)], "₹25 – 50 Lakh", "We want an automatic FFS machine with a multihead weigher for snack packing.", "Quotation Sent", 30, True),
    ("Demo Customer", "Sample Foods Pvt. Ltd.", "customer@example.com", "+91 98765 43210", [(7, 2)], "Below ₹5 Lakh", "Two band sealers for our secondary packing section.", "New", 7, True),
    ("Pooja Sharma", "Sharma Pharma Pack", "pooja@example.com", "+91 98250 66666", [(6, 1)], "₹5 – 10 Lakh", "Vacuum packing for herbal powder sachets.", "Rejected", 130, False),
    ("Sanjay Kapoor", "Kapoor Logistics", "sanjay@example.com", "+91 98250 77777", [(11, 1)], "₹5 – 10 Lakh", "End-of-line carton sealing and strapping.", "Under Review", 15, False),
    ("Farhan Ali", "Ali Beverages", "farhan@example.com", "+91 98250 88888", [(8, 1)], "₹5 – 10 Lakh", "Shrink wrapping for water bottle bundles.", "New", 3, False),
]

CONTACT_MESSAGES = [
    ("Arjun Nair", "arjun@example.com", "+91 98111 22222", "Spare parts availability", "Do you stock sealing jaws for the MB-C800 model? Please share lead time.", "New"),
    ("Sneha Kulkarni", "sneha@example.com", "", "Factory visit", "We would like to visit your factory next month to see machines running. Is that possible?", "Read"),
    ("Dev Patel", "dev@example.com", "+91 98222 33333", "Distributor enquiry", "We run a packaging supplies shop in Surat and are interested in a dealership.", "Replied"),
    ("Ritu Singh", "ritu@example.com", "", "Training schedule", "Please share the operator training schedule and charges.", "New"),
]

