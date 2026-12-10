# Mango RAG Test-Set Auditor

An interactive Streamlit dashboard for auditing synthetic test sets in RAG systems.

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

Navigate to http://localhost:8501

## Features

- 6 interactive pages analyzing synthetic test quality
- Statistical analysis (Wilson CI, chi-square tests)
- Interactive Plotly visualizations  
- PDF/CSV/MD export capabilities
- Custom data upload support

## Deployment

### Docker
```bash
docker build -t mango-rag-auditor .
docker run -p 8501:8501 mango-rag-auditor
```

### Streamlit Cloud
Push to GitHub and deploy via share.streamlit.io

## Testing

```bash
pytest tests/
```

## Project Structure

- app.py - Main application
- app/ - Core modules (data, utils, charts, exports)
- pages/ - Six dashboard pages
- tests/ - Test suite

For full documentation, see the in-app help sections.
