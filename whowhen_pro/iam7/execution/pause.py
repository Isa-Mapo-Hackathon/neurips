"""Synchronously stop new admissions; already reserved calls may finish."""
import sys
from budget import suspend_admission
from launch import RUN_ROOT

if __name__ == '__main__':
    suspend_admission(RUN_ROOT, ' '.join(sys.argv[1:]) or 'Home hold; explicit clearance required')
    print('Paid admission suspended at the durable reservation boundary; admitted calls may drain.')
