# Contributing to AI Face Recognition Attendance System

First off, thank you for considering contributing to this project! 🎉

## Code of Conduct

This project adheres to a code of conduct. By participating, you are expected to uphold this code.

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check the existing issues to avoid duplicates. When you create a bug report, include as many details as possible:

- **Use a clear and descriptive title**
- **Describe the exact steps to reproduce the problem**
- **Provide specific examples**
- **Describe the behavior you observed and what you expected**
- **Include screenshots if applicable**
- **Include your environment details** (OS, Python version, Node version)

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion:

- **Use a clear and descriptive title**
- **Provide a detailed description of the suggested enhancement**
- **Explain why this enhancement would be useful**
- **List any alternative solutions you've considered**

### Pull Requests

1. **Fork the repository** and create your branch from `main`
2. **Follow the existing code style**
3. **Write clear commit messages**
4. **Include comments in your code** where necessary
5. **Update documentation** if you're changing functionality
6. **Test your changes** thoroughly
7. **Submit a pull request** with a clear description

## Development Setup

### Backend Development

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py runserver
```

### Frontend Development

```bash
cd frontend
npm install
npm start
```

## Coding Standards

### Python (Backend)

- Follow PEP 8 style guide
- Use meaningful variable names
- Add docstrings to functions and classes
- Keep functions focused and concise
- Use type hints where appropriate

```python
def calculate_face_distance(encoding1: np.ndarray, encoding2: np.ndarray) -> float:
    """
    Calculate the Euclidean distance between two face encodings.
    
    Args:
        encoding1: First face encoding array
        encoding2: Second face encoding array
        
    Returns:
        Distance value between 0.0 and 1.0
    """
    return np.linalg.norm(encoding1 - encoding2)
```

### JavaScript (Frontend)

- Use ES6+ features
- Use functional components with hooks
- Follow React best practices
- Use meaningful component and variable names
- Add PropTypes for type checking

```javascript
import PropTypes from 'prop-types';

function StudentCard({ student, onDelete }) {
  // Component logic
}

StudentCard.propTypes = {
  student: PropTypes.shape({
    id: PropTypes.number.isRequired,
    name: PropTypes.string.isRequired,
  }).isRequired,
  onDelete: PropTypes.func.isRequired,
};
```

## Git Commit Messages

- Use present tense ("Add feature" not "Added feature")
- Use imperative mood ("Move cursor to..." not "Moves cursor to...")
- Limit first line to 72 characters
- Reference issues and pull requests

Examples:
```
Add student bulk import feature
Fix face detection bug in low light
Update README with deployment instructions
Refactor attendance marking logic
```

## Testing

### Backend Tests

```bash
cd backend
python manage.py test
```

### Frontend Tests

```bash
cd frontend
npm test
```

## Areas for Contribution

### High Priority
- [ ] Multi-factor authentication
- [ ] Email notification system
- [ ] Export reports to PDF/Excel
- [ ] Real-time dashboard with charts
- [ ] Mobile app development

### Medium Priority
- [ ] Batch face enrollment
- [ ] Geolocation-based attendance
- [ ] Attendance analytics
- [ ] Docker containerization
- [ ] CI/CD pipeline

### Low Priority
- [ ] Dark mode UI
- [ ] Multilingual support
- [ ] Accessibility improvements
- [ ] Performance optimization
- [ ] Additional authentication methods

## Questions?

Feel free to create an issue with the `question` label or reach out to the maintainers.

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

**Thank you for your contribution! 🙏**
