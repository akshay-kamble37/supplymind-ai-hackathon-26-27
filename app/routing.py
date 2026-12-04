"""Exact small-instance closed route using a recorded travel-time matrix."""
def solve_route(data):
    # Held-Karp dynamic programming. Depot index 0, at most 12 stops.
    stops=data['stops'];m=data['minutes'];n=len(stops)
    if sum(data['demands'])>data['vehicle_capacity']:
        return {'status':'INFEASIBLE','reason':'Vehicle capacity exceeded'}
    states={(1<<j,j):(m[0][j],[0,j]) for j in range(1,n)}
    for mask in range(1,1<<n):
        if mask&1:continue
        for j in range(1,n):
            if (mask,j) not in states:continue
            cost,path=states[mask,j]
            for k in range(1,n):
                if mask&(1<<k):continue
                key=(mask|(1<<k),k);candidate=(cost+m[j][k],path+[k])
                if key not in states or candidate<states[key]:states[key]=candidate
    full=(1<<n)-2
    cost,path=min((states[full,j][0]+m[j][0],states[full,j][1]+[0]) for j in range(1,n))
    if cost>data['deadline_minutes']:return {'status':'INFEASIBLE','reason':'Shortest route exceeds deadline','minimum_minutes':cost}
    verified=sorted(path[1:-1])==list(range(1,n)) and sum(m[a][b] for a,b in zip(path,path[1:]))==cost
    if not verified:raise RuntimeError('Route validation failed')
    return {'status':'OPTIMAL','route':[stops[i] for i in path],'minutes':cost,'verified':verified,'scope':'recorded matrix, one vehicle, closed route; no live navigation'}
