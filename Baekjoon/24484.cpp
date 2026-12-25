#include <bits/stdc++.h>
using namespace std;

int n, m, r;
vector<int> adj[100004];
long long visited[100004];
long long depth[100004];
int cnt = 0;

void dfs(int cur) {
    visited[cur] = ++cnt;
    for (int next : adj[cur]) {
        if (!visited[next]) {
            depth[next] = depth[cur] + 1;
            dfs(next);
        }
    }
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    cin >> n >> m >> r;
    for (int i = 0; i < m; i++) {
        int s, e;
        cin >> s >> e;
        adj[s].push_back(e);
        adj[e].push_back(s);
    }

    for (int i = 1; i <= n; i++) {
        if (adj[i].size()) sort(adj[i].rbegin(), adj[i].rend());
    }

    memset(depth, -1, sizeof(depth));

    depth[r] = 0;
    dfs(r);

    long long sum = 0;
    for (int i = 1; i <= n; i++) {
        sum += visited[i] * depth[i];
    }

    cout << sum;

    return 0;
}
