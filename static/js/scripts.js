let currentUser = {};

// LOGIN
document.getElementById('login-btn').addEventListener('click', () => {
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;

    fetch('/login', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({username, password})
    })
    .then(res => res.json())
    .then(data => {
        if (data.user_id) {
            currentUser = data;
            document.getElementById('login-message').innerText = "Login successful!";
            document.getElementById('login-section').classList.add('hidden');
            document.getElementById('users-section').classList.remove('hidden');
            if(currentUser.role_id == 1) {
                document.getElementById('audit-section').classList.remove('hidden');
            }
        } else {
            document.getElementById('login-message').innerText = data.error;
        }
    });
});

// FETCH USERS
document.getElementById('fetch-users-btn').addEventListener('click', () => {
    fetch('/users', {
        headers: {
            'X-User-ID': currentUser.user_id,
            'X-Username': document.getElementById('username').value,
            'role_id': currentUser.role_id
        }
    })
    .then(res => res.json())
    .then(data => {
        const list = document.getElementById('users-list');
        list.innerHTML = '';
        data.users.forEach(user => {
            const li = document.createElement('li');
            li.innerText = `${user.username} | ${user.email || ''} | ${user.phone || ''}`;
            list.appendChild(li);
        });
    });
});

// ADD USER
document.getElementById('add-user-btn').addEventListener('click', () => {
    const username = document.getElementById('new-username').value;
    const password = document.getElementById('new-password').value;
    const role_id = parseInt(document.getElementById('new-role').value);
    const dept_id = parseInt(document.getElementById('new-dept').value);

    fetch('/adduser', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-User-ID': currentUser.user_id,
            'X-Username': document.getElementById('username').value
        },
        body: JSON.stringify({username, password, role_id, dept_id})
    })
    .then(res => res.json())
    .then(data => {
        document.getElementById('add-user-message').innerText = data.message;
        document.getElementById('new-username').value = '';
        document.getElementById('new-password').value = '';
        document.getElementById('new-role').value = '';
        document.getElementById('new-dept').value = '';
    });
});

// FETCH AUDIT LOGS
document.getElementById('fetch-logs-btn').addEventListener('click', () => {
    fetch('/auditlogs', {
        headers: {
            'X-User-ID': currentUser.user_id,
            'X-Username': document.getElementById('username').value
        }
    })
    .then(res => res.json())
    .then(data => {
        const list = document.getElementById('logs-list');
        list.innerHTML = '';
        data.logs.forEach(log => {
            const li = document.createElement('li');
            li.innerText = `[${log.operation}] Table: ${log.table_name}, User ID: ${log.user_id}, Timestamp: ${log.timestamp}`;
            list.appendChild(li);
        });
    });
});
