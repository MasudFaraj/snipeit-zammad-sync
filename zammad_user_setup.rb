u = User.find_or_initialize_by(email: 'maidamasud1@gmail.com')
u.login = 'maidamasud1@gmail.com'
u.firstname = 'Admin'
u.lastname = 'User'
u.active = true
u.verified = true

# Ensure Admin and Agent roles are assigned
required_roles = Role.where(name: ['Admin', 'Agent']).pluck(:id)
u.role_ids = (u.role_ids.to_a | required_roles)

# Reset password and unlock
u.password = 'Msj:))m1s2j3'
u.login_failed = 0

# Required audit fields
if u.new_record?
  u.created_by_id = 1
end
u.updated_by_id = 1

u.save!
puts "User=#{u.email} id=#{u.id} roles=#{u.roles.map(&:name).join(',')}"

