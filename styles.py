def load_custom_css():
    return """
        <style>
        /* Main container styling */
        .main {
            padding: 2rem;
            max-width: 1200px;
            margin: 0 auto;
        }
        
        /* Header styling */
        h1 {
            color: #1f77b4;
            text-align: center;
            margin-bottom: 1rem;
        }
        
        /* Button styling */
        .stButton>button {
            width: 100%;
            height: 3em;
            margin-top: 1em;
            background-color: #1f77b4;
            color: white;
            border: none;
            border-radius: 0.3rem;
            transition: all 0.3s ease;
        }
        
        .stButton>button:hover {
            background-color: #155987;
            transform: translateY(-2px);
        }

        .stButton>button:focus {
            outline: 2px solid #1f77b4;
            outline-offset: 2px;
        }

        /* Card styling */
        .metric-card {
            background-color: #f8f9fa;
            padding: 1.5rem;
            border-radius: 0.5rem;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin: 1rem 0;
        }

        .metric-card:hover {
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
            transform: translateY(-2px);
            transition: all 0.3s ease;
        }

        /* Table styling */
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 1rem 0;
        }

        table th, table td {
            border: 1px solid #ddd;
            padding: 0.8rem;
            text-align: left;
        }

        table th {
            background-color: #1f77b4;
            color: white;
        }

        table tr:nth-child(even) {
            background-color: #f2f2f2;
        }

        table tr:hover {
            background-color: #ddd;
        }

        /* Success message styling */
        .success-message {
            padding: 1rem;
            background-color: #d4edda;
            color: #155724;
            border-radius: 0.3rem;
            margin: 1rem 0;
            text-align: center;
        }

        /* Error message styling */
        .error-message {
            padding: 1rem;
            background-color: #f8d7da;
            color: #721c24;
            border-radius: 0.3rem;
            margin: 1rem 0;
            text-align: center;
        }

        /* Warning message styling */
        .warning-message {
            padding: 1rem;
            background-color: #fff3cd;
            color: #856404;
            border-radius: 0.3rem;
            margin: 1rem 0;
            text-align: center;
        }

        /* Info message styling */
        .info-message {
            padding: 1rem;
            background-color: #d1ecf1;
            color: #0c5460;
            border-radius: 0.3rem;
            margin: 1rem 0;
            text-align: center;
        }

        /* Progress bar styling */
        .progress-bar {
            width: 100%;
            background-color: #f3f3f3;
            border-radius: 0.3rem;
            overflow: hidden;
            margin: 1rem 0;
        }

        .progress-bar-inner {
            height: 1rem;
            background-color: #1f77b4;
            width: 50%; /* Adjust dynamically */
            transition: width 0.3s ease;
        }
        </style>
    """