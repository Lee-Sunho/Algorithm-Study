#include <bits/stdc++.h>
using namespace std;

int n, m;
vector<int> v;

void func(vector<int>& temp) {
    if (temp.size() == m) {
        for (int i = 0; i < temp.size(); i++) {
            cout << temp[i] << ' ';
        }
        cout << '\n';
        return;
    }
    for (int i = 0; i < n; i++) {
        temp.push_back(v[i]);
        func(temp);
        temp.pop_back();
    }
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    cin >> n >> m;
    for (int i = 0; i < n; i++) {
        int x;
        cin >> x;
        v.push_back(x);
    }

    sort(v.begin(), v.end());
    vector<int> temp;
    func(temp);

    return 0;
}