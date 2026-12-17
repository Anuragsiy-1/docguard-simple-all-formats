"""Decisive seal-first document policy."""
def decide(seal_status:str, flagged:bool=False, risk:str='low')->str:
 if seal_status=='VALID': return 'ACCEPT'
 if seal_status=='INVALID': return 'REJECT'
 if flagged:return 'HUMAN_REVIEW'
 return 'ACCEPT' if risk=='low' else 'HUMAN_REVIEW'
