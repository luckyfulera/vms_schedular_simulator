import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from src.gui.main_window import VMSchedulerGUI
from PyQt5.QtWidgets import QApplication

def main():
    """Main entry point for the VM Scheduler application (PyQt5 GUI)."""
    app = QApplication(sys.argv)
    window = VMSchedulerGUI()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main() 